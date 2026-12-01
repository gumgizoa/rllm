"""Keep ``reward/rubric.yaml`` of agentos_bugfix in step with the documents, and score it on the golden run.

    python -m recipe.grpo.qwen3_5.workflows.agentos_bugfix.check_rubric            # rewrite the lines, hashes and self-check
    python -m recipe.grpo.qwen3_5.workflows.agentos_bugfix.check_rubric --check    # exit 1 when they are stale

``rubric.yaml`` is the source since 2026-12-01: it is edited by hand. Until then it was derived from agentos_v2's rubric
on every change (``derive_rubric.py`` and ``review_steps.py``, removed; ``CHANGES.md`` has what they did). This script
does the two things of that derivation an edit by hand still needs:

1. sources: each item's quote is looked up in this workflow's documents and its ``lines`` rewritten, and each
   document's ``sha256`` is rewritten. A quote that is not found is an error: reword the quote, or take the source out.
   The line numbers inside ``modality_evidence`` are not kept up (nothing is scored from them);
2. the golden run and its variants (``selftest_golden.py``) are scored and the result recorded under
   ``generated.selftest``.

``--check`` does the first without writing and reads the recorded self-check; the tests run the self-check itself.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
RUBRIC = HERE / "reward" / "rubric.yaml"


def ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


class Doc:
    """A document's text with whitespace collapsed, and the line each position came from."""

    def __init__(self, path: Path):
        self.sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        self.raw = path.read_text(encoding="utf-8")
        self.text, self.line_at = "", []
        for no, line in enumerate(self.raw.split("\n"), 1):
            for tok in line.split():
                if self.text:
                    self.text += " "
                    self.line_at.append(no)
                self.text += tok
                self.line_at += [no] * len(tok)

    def find(self, quote: str) -> tuple[int, int] | None:
        """Lines of ``quote`` (``...`` may elide text between its parts, in order), or None."""
        parts = [p for p in re.split(r"\s*(?:\.\.\.|…)\s*", ws(quote)) if p]
        pos, first = 0, None
        for p in parts:
            i = self.text.find(p, pos)
            if i < 0:
                return None
            first = i if first is None else first
            pos = i + len(p)
        return (self.line_at[first], self.line_at[pos - 1]) if parts else None


def relocate(rub: dict) -> tuple[list[str], list[str]]:
    """Rewrite the documents' hashes and the quotes' lines in ``rub``; (what changed, the quotes that are not found)."""
    docs = {s["id"]: Doc(HERE / s["path"]) for s in rub["sources"]}
    changed, missing = [], []
    for s in rub["sources"]:
        if s["sha256"] != docs[s["id"]].sha256:
            changed.append(f"{s['path']}: sha256")
            s["sha256"] = docs[s["id"]].sha256
    for it in rub["items"]:
        for src in it.get("sources") or []:
            hit = docs[src["doc"]].find(src["quote"])
            if hit is None:
                missing.append(f"{it['id']}: {src['doc']}: {src['quote'][:100]}")
            elif list(hit) != src.get("lines"):
                changed.append(f"{it['id']}: {src['doc']} lines {src.get('lines')} -> {list(hit)}")
                src["lines"] = list(hit)
    return changed, missing


def selftest(rubric_path: Path = RUBRIC) -> dict:
    """The golden run and its honest variants and mutations scored on the rubric."""
    from ...workflow_rubric import schema as S
    from ...workflow_rubric.generator import selftest as G
    from . import selftest_golden as golden

    rub = G.with_docs(S.load(rubric_path), HERE)
    th, _ = G.thresholds_of(rub)
    res = G.check(rub, golden.golden, thresholds=th, variants=golden.VARIANTS)
    return {
        "status": res["status"], "golden": res.get("golden"), "golden_signals": res.get("golden_signals"),
        "golden_failing": res.get("golden_failing"), "thresholds": th,
        "results": [{k: r.get(k) for k in ("mutation", "kind", "status", "compliance")} for r in res.get("results", [])],
        "failures": res.get("failures", []),
    }


def dump(rub: dict) -> str:
    return yaml.safe_dump(rub, sort_keys=False, allow_unicode=True, width=120)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="report what is stale instead of writing")
    args = ap.parse_args(argv)
    text = RUBRIC.read_text(encoding="utf-8")
    rub = yaml.safe_load(text)
    changed, missing = relocate(rub)
    for m in missing:
        print("quote not found:", m, file=sys.stderr)
    if args.check:
        for c in changed:
            print("stale:", c, file=sys.stderr)
        recorded = (rub.get("generated") or {}).get("selftest") or {}
        if recorded.get("status") != "passed":
            print(f"recorded self-check: {recorded.get('status')}", file=sys.stderr)
        if dump(rub) != text and not changed:
            print("rubric.yaml is not in the form this script writes: rerun check_rubric.py", file=sys.stderr)
        return 0 if not missing and dump(rub) == text and recorded.get("status") == "passed" else 1
    if missing:
        return 1
    RUBRIC.write_text(dump(rub), encoding="utf-8")
    st = selftest(RUBRIC)
    rub["generated"]["selftest"] = st
    RUBRIC.write_text(dump(rub), encoding="utf-8")
    print(f"items {len(rub['items'])}, lines or hashes rewritten {len(changed)}")
    print(f"selftest {st['status']}: golden {st['golden']}")
    for f in st["failures"][:12]:
        print("  ", f[:200])
    return 0 if st["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
