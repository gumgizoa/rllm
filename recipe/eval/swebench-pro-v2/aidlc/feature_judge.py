#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.8"]
# ///
"""Stage 2: classify the intent of SWE-bench Pro V2 tasks with Claude and pick the new features.

Runs after ``feature_prefilter.py``. Three steps, each resumable:

  judge     Claude Sonnet 5.5 labels every task in scope with the prompt in
            ``judge_prompt.py`` (new_feature / enhancement / bug_fix /
            refactor / other, plus an AI-DLC fit rating that is only recorded).
  rejudge   Claude Opus 5.5 labels again
              - the prefilter-kept tasks whose Sonnet answer is uncertain: it
                disagrees with Scale's ``issue_specificity`` on the new-feature
                boundary, its confidence is below ``--min-confidence``, or
                another model served it;
              - every rescue candidate (below).
  finalize  Final label = Opus answer when there is one, else Sonnet's. A task
            goes into the subset when the final label is new_feature and it is
              - kept by the prefilter, or
              - a rescue candidate: dropped by the prefilter for a low ratio
                (it does add new components), labeled new_feature by Sonnet,
                and its statement lists new interfaces. Such a task is a
                feature that also edits a lot of existing code, and its
                interface is specified up front. Its final label is always
                Opus's.
            Writes ``subset-ids-feat.txt`` and ``out/final_report.jsonl``.

Usage (from the rllm repo root; the API key is read from ``aidlc/.env``)::

    export RLLM_HOME=/data/MMI/eungizoa/rllm-home
    J="uv run --script recipe/eval/swebench-pro-v2/aidlc/feature_judge.py"
    $J judge --scope all       # or --scope prefilter (only the prefilter-kept tasks)
    $J rejudge
    $J finalize

Every answer is appended to ``out/judge_cache.jsonl`` as soon as it arrives,
keyed by (instance id, model, prompt version), so an interrupted run resumes.
The system prompt carries a cache breakpoint, so every request after the first
reads it from the prompt cache.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import anthropic

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HERE, OUT_DIR, load_tasks, new_interfaces, read_jsonl, write_jsonl  # noqa: E402
from judge_prompt import LABELS, OUTPUT_SCHEMA, PROMPT_VERSION, SYSTEM_PROMPT, build_user_message  # noqa: E402

JUDGE_MODEL = "claude-sonnet-5-5"
REJUDGE_MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_ATTEMPTS = 4

CACHE_PATH = OUT_DIR / "judge_cache.jsonl"
PREFILTER_PATH = OUT_DIR / "prefilter_report.jsonl"
FINAL_PATH = OUT_DIR / "final_report.jsonl"
SUBSET_PATH = HERE / "subset-ids-feat.txt"


def load_env_file(path: Path) -> None:
    """Export KEY=VALUE lines of ``path`` unless the variable is already set."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        os.environ.setdefault(key, value.strip().strip("'\""))


def load_cache() -> dict[tuple, dict]:
    cache = {}
    for row in read_jsonl(CACHE_PATH):
        if row.get("prompt_version") == PROMPT_VERSION and row.get("intent") in LABELS:
            cache[(row["instance_id"], row["model"])] = row
    return cache


def load_prefilter() -> dict[str, dict]:
    rows = read_jsonl(PREFILTER_PATH)
    if not rows:
        raise SystemExit(f"{PREFILTER_PATH} is missing; run feature_prefilter.py first")
    return {r["instance_id"]: r for r in rows}


def is_rescue(task: dict, prefilter_row: dict, sonnet: dict | None) -> bool:
    """Dropped only for a low new-component ratio, but a specified new feature by Sonnet."""
    return prefilter_row["reason"] == "low_ratio" and sonnet is not None and sonnet["intent"] == "new_feature" and bool(new_interfaces(task["description"]))


def scale_disagrees(intent: str, scale_kind: str) -> bool:
    """Disagreement on the new-feature boundary only: the label the subset depends on."""
    if intent == "new_feature":
        return "feat" not in scale_kind
    return scale_kind == "feat"


# ------------------------------------------------------------------------ calls


async def classify(client: anthropic.AsyncAnthropic, model: str, effort: str, task: dict) -> dict:
    base = {"instance_id": task["instance_id"], "repo": task["repo"], "model": model}
    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.time()
        try:
            resp = await client.beta.messages.create(
                model=model,
                max_tokens=16000,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": build_user_message(task)}],
                output_config={"effort": effort, "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
            )
        except (anthropic.BadRequestError, anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.NotFoundError) as e:
            return {**base, "intent": None, "error": f"{type(e).__name__}: {e.message[:300]}"}
        except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            last_error = f"{type(e).__name__}: {str(e)[:300]}"
            await asyncio.sleep(min(120, 10 * 2 ** (attempt - 1)))
            continue

        usage = resp.usage
        meta = {
            "served_model": resp.model,
            "stop_reason": resp.stop_reason,
            "request_id": resp._request_id,
            "input_tokens": usage.input_tokens,
            "cache_read_input_tokens": usage.cache_read_input_tokens,
            "cache_creation_input_tokens": usage.cache_creation_input_tokens,
            "output_tokens": usage.output_tokens,
            "seconds": round(time.time() - start, 1),
            "attempts": attempt,
        }
        if resp.stop_reason == "refusal":
            category = resp.stop_details.category if resp.stop_details else None
            return {**base, **meta, "intent": None, "error": f"refusal: {category}"}
        if resp.stop_reason == "max_tokens":
            last_error = "max_tokens"
            continue
        text = next((b.text for b in resp.content if b.type == "text"), "")
        try:
            answer = json.loads(text)
        except json.JSONDecodeError:
            last_error = f"unparseable answer: {text[:200]!r}"
            continue
        answer["confidence"] = max(0.0, min(1.0, float(answer.get("confidence", 0.0))))
        return {**base, **answer, **meta, "effort": effort, "prompt_version": PROMPT_VERSION}
    return {**base, "intent": None, "error": last_error}


async def run(tasks: list[dict], model: str, effort: str, concurrency: int) -> None:
    cache = load_cache()
    todo = [t for t in tasks if (t["instance_id"], model) not in cache]
    print(f"{model} effort={effort}: cached {len(tasks) - len(todo)}, to classify {len(todo)}", flush=True)
    if not todo:
        return
    client = anthropic.AsyncAnthropic(max_retries=4, timeout=900.0)
    lock = asyncio.Lock()
    counts: Counter = Counter()
    tokens: Counter = Counter()
    errors: list[dict] = []

    async def one(task: dict) -> None:
        row = await classify(client, model, effort, task)
        async with lock:
            counts[row.get("intent") or "error"] += 1
            for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"):
                tokens[k] += row.get(k) or 0
            if row.get("intent"):
                CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
                with CACHE_PATH.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            else:
                errors.append(row)
            done = sum(counts.values())
            if done % 25 == 0 or done == len(todo):
                print(f"... {done}/{len(todo)} {dict(counts)} tokens {dict(tokens)}", flush=True)

    # The first request writes the system prompt into the prompt cache; the
    # rest read it instead of each writing their own copy.
    await one(todo[0])
    sem = asyncio.Semaphore(concurrency)

    async def bounded(task: dict) -> None:
        async with sem:
            await one(task)

    await asyncio.gather(*(bounded(t) for t in todo[1:]))
    for e in errors:
        print(f"  error {e['instance_id']}: {e.get('error')}")
    if errors:
        print(f"{len(errors)} task(s) failed; run the same command again to retry them")


# ------------------------------------------------------------------------ steps


def select_rejudge(tasks: list[dict], prefilter: dict[str, dict], min_confidence: float) -> list[dict]:
    cache = load_cache()
    picked = []
    for t in tasks:
        s = cache.get((t["instance_id"], JUDGE_MODEL))
        if s is None:
            continue
        if is_rescue(t, prefilter[t["instance_id"]], s):
            picked.append(t)
            continue
        if not prefilter[t["instance_id"]]["keep"]:
            continue
        if scale_disagrees(s["intent"], t["scale_kind"]) or s["confidence"] < min_confidence or s.get("served_model") != JUDGE_MODEL:
            picked.append(t)
    return picked


def finalize(tasks: list[dict], prefilter: dict[str, dict]) -> None:
    cache = load_cache()
    report = []
    for t in tasks:
        iid = t["instance_id"]
        s, o = cache.get((iid, JUDGE_MODEL)), cache.get((iid, REJUDGE_MODEL))
        final = o or s
        p = prefilter[iid]
        selection = "prefilter" if p["keep"] else "rescue" if is_rescue(t, p, s) else None
        # A rescued task needs Opus's agreement, not Sonnet's alone.
        if selection == "rescue":
            final = o
        report.append(
            {
                "instance_id": iid,
                "repo": t["repo"],
                "repo_language": t["repo_language"],
                "scale_kind": t["scale_kind"],
                "scale_issue_specificity": t["issue_specificity"],
                "prefilter_keep": p["keep"],
                "prefilter_reason": p["reason"],
                "new_component_ratio": (p.get("stats") or {}).get("new_component_ratio"),
                "edited_lines": (p.get("stats") or {}).get("edited_lines"),
                "source_files": (p.get("stats") or {}).get("source_files"),
                "new_components": (p.get("stats") or {}).get("new_components"),
                "new_interfaces": len(new_interfaces(t["description"])),
                "selection": selection,
                "sonnet_intent": s and s["intent"],
                "sonnet_confidence": s and s["confidence"],
                "opus_intent": o and o["intent"],
                "opus_confidence": o and o["confidence"],
                "intent": final and final["intent"],
                "intent_model": final and final["model"],
                "fixes_defect": final and final["fixes_defect"],
                "well_specified": final and final["well_specified"],
                "rationale": final and final["rationale"],
                "aidlc_fit": final and final["aidlc_fit"],
                "aidlc_rationale": final and final["aidlc_rationale"],
                "keep": bool(selection and final and final["intent"] == "new_feature"),
            }
        )
    write_jsonl(FINAL_PATH, report)

    missing = [r["instance_id"] for r in report if r["selection"] and r["intent"] is None]
    if missing:
        print(f"WARNING: {len(missing)} candidate(s) have no final label yet (run judge / rejudge), e.g. {missing[:3]}")
    kept = [r for r in report if r["keep"]]
    lines = [
        "# SWE-bench Pro V2 feature-development subset for AI-DLC experiments.",
        "# Generated by recipe/eval/swebench-pro-v2/aidlc/feature_judge.py finalize; do not edit by hand.",
        f"# Rule: feature_prefilter.py keep (new-component ratio > {next(iter(prefilter.values()))['min_ratio']})"
        f" AND final intent == new_feature ({JUDGE_MODEL}, re-judged by {REJUDGE_MODEL}; prompt {PROMPT_VERSION}).",
        "# Plus rescued tasks: prefilter low_ratio, new interfaces listed, new_feature by both models.",
        f"# {len(kept)} of {len(report)} tasks ({sum(r['selection'] == 'prefilter' for r in kept)} prefilter + {sum(r['selection'] == 'rescue' for r in kept)} rescued).",
        *sorted(r["instance_id"] for r in kept),
    ]
    SUBSET_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"kept {len(kept)}/{len(report)} -> {SUBSET_PATH}\nreport -> {FINAL_PATH}")
    summarize(report)


def crosstab(title: str, rows: list[dict], row_key, col_key, cols: list[str] | None = None) -> None:
    table: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        table[str(row_key(r))][str(col_key(r))] += 1
    cols = cols or sorted({c for v in table.values() for c in v})
    width = max([len(title)] + [len(k) for k in table]) + 2
    print(f"\n{title:<{width}}" + "".join(f"{c:>13}" for c in cols) + f"{'total':>8}")
    for k in sorted(table, key=lambda k: -sum(table[k].values())):
        print(f"{k:<{width}}" + "".join(f"{table[k][c]:>13}" for c in cols) + f"{sum(table[k].values()):>8}")


def summarize(report: list[dict]) -> None:
    labeled = [r for r in report if r["intent"]]
    labels = list(LABELS)
    crosstab("Scale kind \\ final intent", labeled, lambda r: r["scale_kind"], lambda r: r["intent"], labels)
    crosstab("prefilter \\ final intent", labeled, lambda r: "kept" if r["prefilter_keep"] else r["prefilter_reason"], lambda r: r["intent"], labels)
    both = [r for r in labeled if r["opus_intent"]]
    if both:
        crosstab("re-judged: sonnet \\ opus", both, lambda r: r["sonnet_intent"], lambda r: r["opus_intent"], labels)
    rescue = [r for r in report if r["selection"] == "rescue"]
    if rescue:
        crosstab("rescue candidates: opus intent", rescue, lambda r: "low_ratio + interfaces", lambda r: r["intent"], labels)
    kept = [r for r in report if r["keep"]]
    crosstab("subset: selection \\ aidlc_fit", kept, lambda r: r["selection"], lambda r: r["aidlc_fit"], ["high", "medium", "low"])
    crosstab("subset: repo \\ aidlc_fit", kept, lambda r: r["repo"], lambda r: r["aidlc_fit"], ["high", "medium", "low"])
    crosstab("subset: language \\ aidlc_fit", kept, lambda r: r["repo_language"], lambda r: r["aidlc_fit"], ["high", "medium", "low"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="step", required=True)
    p_judge = sub.add_parser("judge", help=f"label tasks with {JUDGE_MODEL}")
    p_judge.add_argument("--scope", choices=["prefilter", "all"], default="prefilter", help="prefilter: only tasks the prefilter kept; all: every task (to see what it drops)")
    p_judge.add_argument("--effort", default="high")
    p_judge.add_argument("--concurrency", type=int, default=64)
    p_judge.add_argument("--limit", type=int, help="Only the first N tasks in scope (smoke test)")
    p_re = sub.add_parser("rejudge", help=f"re-label uncertain and rescue-candidate tasks with {REJUDGE_MODEL}")
    p_re.add_argument("--min-confidence", type=float, default=0.8)
    p_re.add_argument("--effort", default="high")
    p_re.add_argument("--concurrency", type=int, default=32)
    sub.add_parser("finalize", help="write subset-ids-feat.txt and out/final_report.jsonl")
    args = parser.parse_args()

    load_env_file(HERE / ".env")
    tasks = load_tasks()
    prefilter = load_prefilter()
    unknown = [t["instance_id"] for t in tasks if t["instance_id"] not in prefilter]
    if unknown:
        raise SystemExit(f"{len(unknown)} task(s) missing from {PREFILTER_PATH}; rerun the prefilter")

    if args.step == "judge":
        scope = tasks if args.scope == "all" else [t for t in tasks if prefilter[t["instance_id"]]["keep"]]
        if args.limit:
            scope = scope[: args.limit]
        asyncio.run(run(scope, JUDGE_MODEL, args.effort, args.concurrency))
    elif args.step == "rejudge":
        picked = select_rejudge(tasks, prefilter, args.min_confidence)
        print(f"{len(picked)} task(s) to re-judge")
        asyncio.run(run(picked, REJUDGE_MODEL, args.effort, args.concurrency))
    else:
        finalize(tasks, prefilter)


if __name__ == "__main__":
    main()
