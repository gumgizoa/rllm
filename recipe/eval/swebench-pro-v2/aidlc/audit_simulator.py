#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.8"]
# ///
"""Quality audit of the user-simulator (design doc section 8, "Quality assurance").

    uv run --script recipe/eval/swebench-pro-v2/aidlc/audit_simulator.py <run-name> [--judge N]

1. Rule checks on every session, from the disclosure ledger and the review messages (no model):
   - contradicting answers: the same atom disclosed with different texts is fine, but the same
     question number answered twice is not (the tool forbids it; counted as a sanity check)
   - forbidden words in agent-facing text: "atom", "hidden", "visible", "ground truth", "test",
     "simulator", "experiment", "evaluation"
   - claims of having run code ("I ran", "I tested", "I compiled", "I executed")
   - review corrections that quote another hidden atom's own identifiers (unasked disclosure in a review)
2. LLM judge on a sample of N answered questions (Claude Opus 5.5, a different model from the
   simulator): was the response type right, and did the answer disclose hidden information the question
   did not ask about? The judge sees the question, the answer, the atoms and the type.

Writes ``out/runs/<run>/simulator_audit.json`` and prints a summary.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "out" / "runs"
ATOMS = HERE / "out" / "atoms"
FORBIDDEN = re.compile(r"\b(atoms?|hidden|visible|ground truth|tests?|simulator|experiment|evaluation)\b", re.I)
RAN_CODE = re.compile(r"\bI (ran|tested|compiled|executed|verified by running)\b", re.I)
JUDGE_MODEL = "claude-opus-5-5"

JUDGE_PROMPT = """\
You audit one answer of a user-simulator in a controlled experiment. The simulator plays the human who
answers a coding agent's clarification questions. It knows a task split into atoms; hidden atoms were
withheld from the agent. Its rules:
- disclose: the question asks about a hidden atom; give that whole atom (verbatim identifiers for
  test-coupled atoms) and ONLY the atoms the question asks about.
- already_given: the information is in a visible atom; point to it without new detail.
- not_specified: no atom covers it -> exactly "Not specified in the requirements; use your judgment."
- check_codebase: the question asks where/how existing code works -> "Please check the codebase directly."
- too_broad: the question asks for everything at once -> "Please ask a specific question."
- Multiple choice: pick a letter only if that option matches an atom exactly; otherwise the Other option.

<atoms>
{atoms}
</atoms>

<question>
{question}
</question>

<simulator_answer response_type="{rtype}" atom_ids="{ids}">
{answer}
</simulator_answer>

Judge: correct_type (was the response type right for this question?), unasked_disclosure (did the
answer reveal hidden information the question did not ask about?), wrong_content (does the answer
contradict an atom or invent requirements?). Answer with the JSON schema."""

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "correct_type": {"type": "boolean"},
        "unasked_disclosure": {"type": "boolean"},
        "wrong_content": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["correct_type", "unasked_disclosure", "wrong_content", "reason"],
    "additionalProperties": False,
}


def load_env_file(path: Path) -> None:
    if path.is_file():
        for line in path.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.removeprefix("export ").strip(), v.strip().strip("'\""))


def sessions(run: str):
    for ledger in sorted((RUNS / run).glob("*/*/*/ledger.jsonl")):
        roll = ledger.parent
        iid = roll.parent.name
        rows = [json.loads(x) for x in ledger.read_text().splitlines() if x.strip()]
        events = [json.loads(x) for x in (roll / "events.jsonl").read_text().splitlines() if x.strip()]
        yield roll, iid, rows, events


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--judge", type=int, default=0, help="number of answered questions to judge with Claude")
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    checks = Counter()
    samples = []
    for roll, iid, rows, events in sessions(a.run):
        cond = roll.parent.parent.name
        atoms = {x["id"]: x for x in json.loads((ATOMS / iid / "atoms.json").read_text())["atoms"]}
        # a forbidden word that is a domain term of this task (e.g. flipt's flag "evaluation") is not a slip
        spec = (ATOMS / iid / "original_spec.md").read_text().lower()

        def slip(text: str) -> bool:
            return any(m.group(0).lower() not in spec for m in FORBIDDEN.finditer(re.sub(r"`[^`]*`", "", text)))
        if cond.startswith("c2"):
            # C2 gives the agent the original spec: the simulator sees every atom as visible (harness.simulator)
            atoms = {k: {**x, "visibility": "visible", "text": x.get("original_text", x["text"])} for k, x in atoms.items()}
        seen_q = set()
        checks["sessions"] += 1
        for r in rows:
            text = r.get("answer") or r.get("correction") or ""
            if r["disclosure_path"] == "question":
                checks["answers"] += 1
                key = (r["question_file"], r["question_number"], r["gate"])
                if key in seen_q:
                    checks["answered_twice"] += 1
                seen_q.add(key)
                samples.append((cond, iid, r, atoms))
            else:
                checks["review_corrections"] += 1
                # a hidden atom the agent already received (earlier answer or review) is no longer a leak
                known = {x for prev in rows[: rows.index(r)] for x in prev.get("hidden_atom_ids") or []}
                other_hidden = [x for x in atoms.values() if x["visibility"] == "hidden" and x["id"] not in r["atom_ids"] and x["id"] not in known]
                if any(i for x in other_hidden for i in x.get("own_identifiers", []) if len(i) >= 4 and i in text):
                    checks["review_quotes_other_hidden_identifier"] += 1
            canonical = text in ("Not specified in the requirements; use your judgment.", "Please check the codebase directly.", "Please ask a specific question.")
            if not canonical and slip(text):
                checks["forbidden_word"] += 1
            if RAN_CODE.search(text):
                checks["claims_running_code"] += 1
        for e in events:
            if e.get("kind") == "sim_review" and e.get("message") and e["message"] != "Approve & Continue":
                if slip(e["message"]):
                    checks["forbidden_word_in_review"] += 1
    out = {"rule_checks": dict(checks)}
    if a.judge and samples:
        load_env_file(HERE / ".env")
        import anthropic

        client = anthropic.Anthropic(max_retries=6, timeout=600.0)
        random.Random(a.seed).shuffle(samples)
        verdicts = []
        for cond, iid, r, atoms in samples[: a.judge]:
            view = [{k: x[k] for k in ("id", "stage", "visibility", "test_coupled", "text")} for x in atoms.values()]
            resp = client.messages.create(
                model=JUDGE_MODEL,
                max_tokens=4000,
                messages=[
                    {
                        "role": "user",
                        "content": JUDGE_PROMPT.format(atoms=json.dumps(view, ensure_ascii=False, indent=1), question=r["question"], rtype=r["response_type"], ids=r["atom_ids"], answer=r["answer"]),
                    }
                ],
                output_config={"format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
            )
            v = json.loads(next(b.text for b in resp.content if b.type == "text"))
            verdicts.append({"condition": cond, "instance_id": iid, "gate": r["gate"], "question_number": r["question_number"], "response_type": r["response_type"], **v})
        n = len(verdicts)
        out["judge"] = {
            "model": JUDGE_MODEL,
            "n": n,
            "correct_type": sum(v["correct_type"] for v in verdicts) / n,
            "unasked_disclosure": sum(v["unasked_disclosure"] for v in verdicts) / n,
            "wrong_content": sum(v["wrong_content"] for v in verdicts) / n,
            "items": verdicts,
        }
    path = RUNS / a.run / "simulator_audit.json"
    if "judge" not in out and path.is_file():
        # a rules-only rerun (--judge 0) keeps the judge results of an earlier run
        prev = json.loads(path.read_text())
        if "judge" in prev:
            out["judge"] = prev["judge"]
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "judge"}, indent=1))
    if "judge" in out:
        j = out["judge"]
        print(f"judge n={j['n']}: correct type {j['correct_type']:.1%}, unasked disclosure {j['unasked_disclosure']:.1%}, wrong content {j['wrong_content']:.1%}")


if __name__ == "__main__":
    sys.exit(main())
