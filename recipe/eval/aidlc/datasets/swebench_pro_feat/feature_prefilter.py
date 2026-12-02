#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["tree-sitter>=0.25", "tree-sitter-language-pack>=0.9", "unidiff>=0.7"]
# ///
"""Stage 1: keep SWE-bench Pro V2 tasks whose gold patch is mostly new components.

Same rule as ``swe-feat/data_collection/collect/feature_filter.py`` (FEA-Bench,
arXiv 2503.06680, Sec. 3.3), extended from Python to the four V2 languages with
tree-sitter. The gold patch is applied to ``base_commit`` in a throwaway git
index; every touched source file is parsed before and after. A component whose
qualified name exists only after the patch is new. A task is kept when

  - it adds at least one new component, and
  - added lines inside new components are more than ``--min-ratio`` (0.25) of
    the edited lines (added + removed) of the gold patch.

Components per language (nested ones count, qualified by their parents):

  python      def / async def / class (decorators included)
  go          func, method (``Recv.Method``), type declaration
  js/ts/tsx   function / generator / class declarations, class methods,
              ``const f = () => {}`` / ``function () {}`` / ``class {}``,
              ``Obj.f = function () {}`` assignments, object-literal methods,
              module-level ``const C = wrap(() => ...)`` (React.memo, forwardRef),
              TS interface / type alias / enum

Two differences from swe-feat, both because V2 covers Go and JS/TS:

  - Machine-written files (header ``Code generated ... DO NOT EDIT`` or
    ``@generated``, and lock files such as go.sum / package-lock.json) are left
    out of both the numerator and the denominator. Otherwise protobuf stubs
    count as new components and dependency bumps dilute the ratio.
  - ``new_component_ratio_raw`` keeps swe-feat's definition (all edited lines)
    for comparison; the decision uses ``new_component_ratio``.

Usage (from the rllm repo root)::

    export RLLM_HOME=/data/MMI/eungizoa/rllm-home
    uv run --script recipe/eval/aidlc/datasets/swebench_pro_feat/feature_prefilter.py

Writes ``out/prefilter_report.jsonl`` (one decision per task, with the new
components) and prints the keep counts by repo and by Scale's label group.
Repositories are cloned blobless into ``.cache/repos/`` and reused.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from tree_sitter_language_pack import get_parser
from unidiff import PatchSet

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the benchmark root: aidlc_exp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling scripts
from aidlc_exp.common import CACHE_DIR, load_tasks, read_ids, write_jsonl  # noqa: E402

MIN_RATIO = 0.25

LANG_BY_EXT = {
    ".py": "python",
    ".go": "go",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".tsx": "tsx",
}
LOCK_FILES = {"go.sum", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Pipfile.lock", "uv.lock"}
GENERATED_RE = re.compile(r"Code generated .* DO NOT EDIT|@generated\b")
GENERATED_HEAD_LINES = 15

FUNC_VALUES = {"arrow_function", "function_expression", "function", "generator_function", "class", "class_expression"}


# --------------------------------------------------------------------------- git


def git(repo_dir: str, *args: str, env: dict | None = None, input_text: str | None = None) -> str:
    result = subprocess.run(["git", "-C", repo_dir, *args], capture_output=True, text=True, env=env, input=input_text, errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])}: {result.stderr.strip()[:300]}")
    return result.stdout


def prepare_repo(repo: str, shas: list[str], cache_dir: str) -> str:
    """Blobless clone (reused) with every base commit present; blobs are fetched on demand."""
    path = os.path.join(cache_dir, repo.replace("/", "__"))
    if not os.path.isfile(os.path.join(path, "HEAD")):
        print(f"cloning {repo} ...", flush=True)
        subprocess.run(["git", "clone", "--bare", "--filter=blob:none", "--quiet", f"https://github.com/{repo}.git", path], check=True)
    missing = [s for s in shas if subprocess.run(["git", "-C", path, "cat-file", "-e", f"{s}^{{commit}}"], capture_output=True).returncode != 0]
    if missing:
        print(f"fetching {len(missing)} base commit(s) of {repo} ...", flush=True)
        git(path, "fetch", "--quiet", "--filter=blob:none", "origin", *missing)
    return path


# ------------------------------------------------------------------- components


def _text(node) -> str:
    return node.text.decode("utf-8", errors="replace")


def _rows(node, lang: str) -> tuple[int, int]:
    end = _python_end_row(node) if lang == "python" else node.end_point[0]
    return node.start_point[0] + 1, end + 1


def _python_end_row(node) -> int:
    """Last row of ``node`` without trailing comments.

    tree-sitter puts comments that follow the last statement of a Python block
    inside the block; ``ast`` (and so swe-feat) ends the definition at its last
    statement.
    """
    while node.named_children:
        tail = [c for c in node.named_children if c.type != "comment"]
        if not tail:
            break
        node = tail[-1]
        if node.type not in (
            "block",
            "decorated_definition",
            "function_definition",
            "class_definition",
            "if_statement",
            "for_statement",
            "while_statement",
            "try_statement",
            "with_statement",
            "match_statement",
            "else_clause",
            "elif_clause",
            "except_clause",
            "finally_clause",
            "case_clause",
        ):
            break
    return node.end_point[0]


def _go_receiver(node) -> str:
    recv = node.child_by_field_name("receiver")
    if recv is None:
        return ""
    stack = [recv]
    while stack:
        n = stack.pop(0)
        if n.type == "type_identifier":
            return _text(n)
        stack.extend(n.children)
    return ""


def _component(node, lang: str, scope_depth: int) -> tuple[str, str, object, object] | None:
    """(name, kind, range node, body to recurse into) when ``node`` defines a component."""
    t = node.type
    name_node = node.child_by_field_name("name")

    if lang == "python":
        if t in ("function_definition", "class_definition") and name_node is not None:
            outer = node.parent if node.parent is not None and node.parent.type == "decorated_definition" else node
            return _text(name_node), "class" if t == "class_definition" else "function", outer, node
        return None

    if lang == "go":
        if t == "function_declaration" and name_node is not None:
            return _text(name_node), "function", node, node
        if t == "method_declaration" and name_node is not None:
            recv = _go_receiver(node)
            return (f"{recv}.{_text(name_node)}" if recv else _text(name_node)), "function", node, node
        if t in ("type_spec", "type_alias") and name_node is not None:
            decl = node.parent
            specs = [c for c in decl.named_children if c.type in ("type_spec", "type_alias")] if decl is not None else []
            outer = decl if decl is not None and decl.type == "type_declaration" and len(specs) == 1 else node
            return _text(name_node), "type", outer, node
        return None

    # javascript / typescript / tsx
    if t in ("function_declaration", "generator_function_declaration") and name_node is not None:
        return _text(name_node), "function", node, node
    if t in ("class_declaration", "abstract_class_declaration") and name_node is not None:
        return _text(name_node), "class", node, node
    if t == "method_definition" and name_node is not None:
        return _text(name_node), "function", node, node
    if t in ("interface_declaration", "type_alias_declaration", "enum_declaration") and name_node is not None:
        return _text(name_node), "type", node, node
    if t == "variable_declarator" and name_node is not None and name_node.type == "identifier":
        value = node.child_by_field_name("value")
        if value is not None and value.type in FUNC_VALUES:
            return _text(name_node), "function", node, value
        if value is not None and value.type == "call_expression" and scope_depth == 0:
            args = value.child_by_field_name("arguments")
            if args is not None and any(a.type in FUNC_VALUES for a in args.named_children):
                return _text(name_node), "function", node, value
        return None
    if t == "assignment_expression":
        left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
        if left is not None and right is not None and right.type in FUNC_VALUES and left.type in ("identifier", "member_expression"):
            outer = node.parent if node.parent is not None and node.parent.type == "expression_statement" else node
            return _text(left), "function", outer, right
        return None
    if t == "pair":
        key, value = node.child_by_field_name("key"), node.child_by_field_name("value")
        if key is not None and value is not None and value.type in FUNC_VALUES:
            return _text(key).strip("'\"`"), "function", node, value
    return None


def parse_components(source: str, lang: str) -> dict[str, dict]:
    """Map qualified name -> component for every component in ``source``."""
    source = source.lstrip("﻿")
    tree = get_parser(lang).parse(source.encode("utf-8"))
    found: dict[str, dict] = {}

    def visit(node, scope: list[str]) -> None:
        for child in node.children:
            comp = _component(child, lang, len(scope))
            if comp is None:
                visit(child, scope)
                continue
            name, kind, outer, body = comp
            qual = ".".join(scope + [name])
            start, end = _rows(outer, lang)
            found.setdefault(qual, {"type": kind, "name": qual, "lines": [start, end]})
            if body is not child:
                # e.g. the arrow function of a declarator: anything between the
                # declarator and its body (type annotations) holds no components.
                visit(body, scope + [name])
            else:
                visit(child, scope + [name])

    visit(tree.root_node, [])
    return found


# --------------------------------------------------------------------- analysis


def file_lang(path: str) -> str | None:
    return LANG_BY_EXT.get(os.path.splitext(path)[1])


def is_generated(source: str) -> bool:
    head = "\n".join(source.splitlines()[:GENERATED_HEAD_LINES])
    return bool(GENERATED_RE.search(head))


def analyze_task(task: dict, repo_dir: str, min_ratio: float) -> dict:
    decision = {"instance_id": task["instance_id"], "repo": task["repo"], "scale_kind": task["scale_kind"], "keep": False}
    try:
        patch_set = PatchSet(task["patch"])
    except Exception as e:
        decision["reason"] = f"patch_parse_error: {e}"
        return decision

    excluded: dict[str, str] = {}
    sources: dict[str, str] = {}
    new_components: dict[str, list[dict]] = defaultdict(list)
    component_lines = 0
    by_lang: Counter = Counter()

    try:
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
            git(repo_dir, "read-tree", task["base_commit"], env=env)
            try:
                git(repo_dir, "apply", "--cached", "--whitespace=nowarn", "-", env=env, input_text=task["patch"])
            except RuntimeError as e:
                decision["reason"] = f"patch_does_not_apply: {e}"
                return decision

            for pf in patch_set:
                if os.path.basename(pf.path) in LOCK_FILES:
                    excluded[pf.path] = "lock_file"
                    continue
                lang = file_lang(pf.path)
                if lang is None or pf.is_removed_file:
                    continue
                new_src = git(repo_dir, "show", f":{pf.path}", env=env)
                if is_generated(new_src):
                    excluded[pf.path] = "generated"
                    continue
                sources[pf.path] = lang
                # A renamed file is compared with its pre-rename path, so moved
                # definitions do not count as new.
                old_path = pf.source_file[2:] if pf.source_file.startswith("a/") else pf.source_file
                old_src = "" if pf.is_added_file else git(repo_dir, "show", f"{task['base_commit']}:{old_path}")
                old = parse_components(old_src, lang) if old_src else {}
                new = parse_components(new_src, lang)
                added = [c for name, c in new.items() if name not in old]
                if not added:
                    continue
                new_components[pf.path].extend(added)
                # Count each added line once, even inside a new class and one of its new methods.
                covered = set()
                for c in added:
                    covered.update(range(c["lines"][0], c["lines"][1] + 1))
                n = sum(1 for hunk in pf for line in hunk if line.is_added and line.target_line_no in covered)
                component_lines += n
                by_lang[lang] += n
    except Exception as e:
        decision["reason"] = f"git_error: {e}"
        return decision

    edited_raw = sum(pf.added + pf.removed for pf in patch_set)
    edited = sum(pf.added + pf.removed for pf in patch_set if pf.path not in excluded)
    edited_src = sum(pf.added + pf.removed for pf in patch_set if pf.path in sources)
    n_components = sum(len(v) for v in new_components.values())
    ratio = component_lines / edited if edited else 0.0
    decision["stats"] = {
        "files": len(patch_set),
        "source_files": len(sources),
        "edited_lines": edited,
        "edited_lines_raw": edited_raw,
        "edited_source_lines": edited_src,
        "excluded_files": excluded,
        "new_components": n_components,
        "new_functions": sum(c["type"] == "function" for v in new_components.values() for c in v),
        "new_classes": sum(c["type"] == "class" for v in new_components.values() for c in v),
        "new_types": sum(c["type"] == "type" for v in new_components.values() for c in v),
        "new_component_lines": component_lines,
        "new_component_lines_by_lang": dict(by_lang),
        "new_component_ratio": round(ratio, 4),
        "new_component_ratio_raw": round(component_lines / edited_raw, 4) if edited_raw else 0.0,
        "new_component_ratio_src": round(component_lines / edited_src, 4) if edited_src else 0.0,
    }
    decision["new_components"] = {p: [c["name"] for c in v] for p, v in new_components.items()}
    if not sources:
        decision["reason"] = "no_source_changes"
    elif n_components == 0:
        decision["reason"] = "no_new_components"
    elif ratio <= min_ratio:
        decision["reason"] = "low_ratio"
    else:
        decision["keep"] = True
        decision["reason"] = "kept"
    return decision


def print_table(title: str, rows: dict[str, Counter]) -> None:
    print(f"\n{title:<32} {'kept':>5} {'total':>6} {'rate':>6}")
    for key in sorted(rows, key=lambda k: -rows[k]["total"]):
        c = rows[key]
        print(f"{key:<32} {c['kept']:>5} {c['total']:>6} {c['kept'] / c['total']:>6.0%}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--min-ratio", type=float, default=MIN_RATIO, help="Keep when new-component lines / edited lines exceeds this (default 0.25)")
    parser.add_argument("--ids", help="Only these instance ids (one per line)")
    parser.add_argument("--max-workers", type=int, default=16)
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent / "prefilter_report.jsonl"))
    args = parser.parse_args()

    tasks = load_tasks(read_ids(args.ids) if args.ids else None)
    print(f"{len(tasks)} tasks")
    by_repo: dict[str, list[str]] = defaultdict(list)
    for t in tasks:
        by_repo[t["repo"]].append(t["base_commit"])
    repo_dirs = {r: prepare_repo(r, sorted(set(s)), str(CACHE_DIR / "repos")) for r, s in sorted(by_repo.items())}

    decisions = {}
    with ProcessPoolExecutor(max_workers=args.max_workers) as pool:
        futures = {pool.submit(analyze_task, t, repo_dirs[t["repo"]], args.min_ratio): t for t in tasks}
        for i, fut in enumerate(as_completed(futures), 1):
            t = futures[fut]
            try:
                decisions[t["instance_id"]] = fut.result()
            except Exception as e:
                decisions[t["instance_id"]] = {"instance_id": t["instance_id"], "repo": t["repo"], "scale_kind": t["scale_kind"], "keep": False, "reason": f"unexpected_error: {e}"}
            if i % 100 == 0:
                print(f"... {i}/{len(tasks)} analyzed", flush=True)

    report = [{**decisions[t["instance_id"]], "min_ratio": args.min_ratio} for t in tasks]
    write_jsonl(Path(args.out), report)

    kept = sum(d["keep"] for d in report)
    print(f"\nkept {kept}/{len(report)} (ratio > {args.min_ratio}) -> {args.out}")
    for reason, n in Counter(d["reason"].split(":")[0] for d in report).most_common():
        print(f"  {reason:<24} {n}")
    for title, key in (("repo", "repo"), ("Scale issue_specificity", "scale_kind")):
        rows: dict[str, Counter] = defaultdict(Counter)
        for d in report:
            rows[d[key]]["total"] += 1
            rows[d[key]]["kept"] += d["keep"]
        print_table(title, rows)


if __name__ == "__main__":
    main()
