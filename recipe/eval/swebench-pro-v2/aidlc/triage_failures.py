#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.8"]
# ///
"""Attribute each discordant failure of a run to a cause (setup defect vs natural model failure).

    uv run --script recipe/eval/swebench-pro-v2/aidlc/triage_failures.py <run-name> [--no-judge]

A lower resolve rate under AI-DLC is a legitimate result; a lower rate caused by a defect of the setup is
not. Discordant pairs (the same task, different verdicts):
  - C1 resolved, C2 failed            -> workflow cost or a workflow / Gate Router defect
  - C1 resolved, C6 round 0 failed    -> as above, plus hidden spec / simulator
  - C2 resolved, C6 round 0 failed    -> hidden spec, simulator, or the agent not recovering information
  - C1 failed, C2 or C6 resolved      -> the workflow helped (recorded, not a defect)

For each failure a dossier is built from the logs (termination, steps, gates reached, violations, hidden
atoms recovered or not and whether a question touched them, simulator answers, UAT failing tests and
errors, the final patch) and Claude Opus 5.5 classifies the cause:
  workflow_defect | simulator_defect | hidden_spec_defect | gate_router_defect | budget | natural_model_failure
with evidence. Writes ``out/runs/<run>/triage.json`` and ``triage.md``.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "out" / "runs"
ATOMS = HERE / "out" / "atoms"
JUDGE_MODEL = "claude-opus-5-5"
ROLLOUT_RE = re.compile(r"\[(instance_[^:\]]+):\d+\] Rollout completed\. Rewards: \[[^:\]]+: ([0-9.]+)\]")
CAUSES = ["workflow_defect", "gate_router_defect", "simulator_defect", "hidden_spec_defect", "budget", "natural_model_failure"]

JUDGE_PROMPT = """\
You diagnose why a coding agent failed a task in a controlled experiment, to decide whether the
experiment's setup is at fault or the failure is a natural model failure.

Setup: the agent (an open model) implements a feature in a real repository. Conditions:
- C1: plain agent, complete spec, no workflow.
- C2: complete spec, but the agent must follow AI-DLC SWE, a staged workflow (reverse engineering,
  requirements, planning, application design, functional design, code generation, build and test) with
  question files and approval gates answered by a user-simulator (an LLM playing the human).
- C6: like C2 but some spec items ("hidden atoms") were removed; the agent must ask for them in question
  files; the simulator discloses a hidden atom only when asked about it. After the agent finishes, hidden
  acceptance tests run (round 0 = before any test feedback).
The same task {comparison}.

Classify the PRIMARY cause of this failure as one of:
- workflow_defect: the workflow rules are confusing, contradictory or wrong for this task and led the
  agent astray (e.g. a rule forced a wrong file location, a stage demanded something impossible).
- gate_router_defect: the orchestrator misread a turn (wrong gate, ignored a question file, sent a wrong
  fixed message) and that derailed the run.
- simulator_defect: the user-simulator answered wrongly, withheld a hidden atom it was asked about,
  disclosed contradicting information, or requested changes without basis.
- hidden_spec_defect: the incomplete spec is broken: it leaks or contradicts, it lost visible information,
  or a hidden atom cannot reasonably be asked for (no natural question would reach it).
- budget: the run ended on the step budget or context because the workflow overhead consumed it while the
  implementation itself was on track (always the cause when the post-hoc hidden tests pass on the patch of a
  run that overflowed).
- natural_model_failure: the setup worked as designed; the agent did not ask, asked badly, received the
  information but implemented it wrongly, or made an ordinary implementation error.
Be strict: choose a *_defect only with concrete evidence in the dossier.

<dossier>
{dossier}
</dossier>

Answer with the JSON schema: cause, evidence (2-4 sentences citing the dossier), fix (one sentence: what
to change in the setup if a defect, else empty)."""

SCHEMA = {
    "type": "object",
    "properties": {"cause": {"type": "string", "enum": CAUSES}, "evidence": {"type": "string"}, "fix": {"type": "string"}},
    "required": ["cause", "evidence", "fix"],
    "additionalProperties": False,
}


def load_env_file(path: Path) -> None:
    if path.is_file():
        for line in path.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.removeprefix("export ").strip(), v.strip().strip("'\""))


def jl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.is_file() else []


def verdicts(run: Path, label: str) -> dict[str, bool]:
    log = run / f"{label}.log"
    if not log.is_file():
        return {}
    text = re.sub(r"\x1b\[[0-9;]*m", "", log.read_text(errors="replace"))
    return {iid: float(r) >= 1.0 for iid, r in ROLLOUT_RE.findall(text)}


def rollout_dir(run: Path, label: str, iid: str) -> Path | None:
    ds = sorted((run / label / iid).glob("attempt*/summary.json")) if (run / label / iid).is_dir() else []
    return ds[-1].parent if ds else None


def route_line(r: dict) -> str:
    flags = [k for k in (r.get("flags") or {}) if k not in ("review_block", "next_block")]
    return f"t{r['turn']} {r['verdict']} {r.get('gate') or ''} {r.get('reason') or ''} {flags}"


def dossier(roll: Path, iid: str, cond: str) -> str:
    s = json.loads((roll / "summary.json").read_text())
    ev = jl(roll / "events.jsonl")
    led = jl(roll / "ledger.jsonl")
    turns = [e for e in ev if e.get("kind") == "turn"]
    routes = [e for e in ev if e.get("kind") == "route"]
    parts = [
        f"condition: {cond}",
        f"termination: {s.get('termination')}; steps used: {turns[-1].get('steps') if turns else 0}; turns: {len(turns)}",
        f"gates approved: {s.get('approved')}; premature finishes: {s.get('premature_finishes')}; skipped gates: {s.get('skipped_gates')}",
        "routing: " + "; ".join(route_line(r) for r in routes)[:3000],
    ]
    atoms = json.loads((ATOMS / iid / "atoms.json").read_text())["atoms"]
    if cond.startswith("c6"):
        disclosed = {a for r in led for a in r.get("hidden_atom_ids") or []}
        hidden = [a for a in atoms if a["visibility"] == "hidden"]
        marks = (f"  {'R' if a['id'] in disclosed else 'X'} {a['id']} [{a['stage']}] {a['text']}" for a in hidden)
        parts.append("hidden atoms (R=recovered, X=not recovered):\n" + "\n".join(marks))
    parts.append(
        "simulator answers:\n"
        + "\n".join(
            f"  {r['gate']} Q{r.get('question_number', '-')} {r['response_type']} {r.get('atom_ids')}: Q="
            + (r.get("question") or "").split("\n", 1)[-1][:300].replace("\n", " ")
            + " | A="
            + (r.get("answer") or r.get("correction") or "")[:300]
            for r in led
        )[:9000]
    )
    reviews = [e for e in ev if e.get("kind") == "sim_review" and e.get("decision") == "request_changes"]
    if reviews:
        parts.append("change requests:\n" + "\n".join(f"  {e['gate']}: {e['message'][:600]}" for e in reviews))
    uat0 = roll / "uat" / "round0" / "result.json"
    if uat0.is_file():
        r = json.loads(uat0.read_text())
        parts.append(f"UAT round 0: passed={r['passed']} f2p_failed={r['f2p_failed'][:20]} p2p_failed={r['p2p_failed'][:20]} error={(r.get('error') or '')[:500]}")
        out = (roll / "uat" / "round0" / "run-script-stdout.txt").read_text(errors="replace") if (roll / "uat" / "round0" / "run-script-stdout.txt").is_file() else ""
        fails = [ln for ln in out.splitlines() if re.search(r"FAIL|Error|assert|panic|expected", ln)]
        parts.append("test output (failure lines):\n" + "\n".join(fails[:60])[:5000])
    if s.get("termination") == "context_exceeded":
        parts.append(
            "NOTE: a run that exceeds the model context is scored as failed: the repository is reset to the base"
            " commit before grading, whatever the patch was. The final patch below is the work at the moment of"
            " the overflow."
        )
        ph = roll / "uat" / "posthoc-final" / "result.json"
        if ph.is_file():
            r = json.loads(ph.read_text())
            parts.append(f"post-hoc hidden tests on that final patch: passed={r['passed']} f2p_failed={r['f2p_failed'][:20]} p2p_failed={r['p2p_failed'][:20]}"
                         + (" -> the implementation was correct; only the overflow made the run fail" if r["passed"] else ""))
    patch = (roll / "final.patch").read_text(errors="replace") if (roll / "final.patch").is_file() else ""
    parts.append(f"final patch ({len(patch)} chars, first 12000):\n{patch[:12000]}")
    tar = roll / "aidlc-docs.tar.gz"
    if tar.is_file():
        with tarfile.open(fileobj=io.BytesIO(tar.read_bytes()), mode="r:gz") as tf:
            names = [m.name for m in tf.getmembers() if m.isfile()]
        parts.append("aidlc-docs files: " + ", ".join(names)[:2000])
    return "\n\n".join(parts)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--no-judge", action="store_true")
    a = p.parse_args()
    run = RUNS / a.run
    v = {lab: verdicts(run, lab) for lab in ("c1", "c2", "c6-L2")}
    c6_0 = {}
    for iid in v["c6-L2"]:
        roll = rollout_dir(run, "c6-L2", iid)
        r0 = roll / "uat" / "round0" / "result.json" if roll else None
        c6_0[iid] = json.loads(r0.read_text())["passed"] if r0 and r0.is_file() else v["c6-L2"][iid]
    cases = []
    for iid in sorted(set(v["c1"]) | set(v["c2"]) | set(c6_0)):
        c1, c2, c6 = v["c1"].get(iid), v["c2"].get(iid), c6_0.get(iid)
        if c1 and c2 is False:
            cases.append((iid, "c2", "was resolved by C1 (complete spec, no workflow) but not by C2"))
        if c1 and c6 is False:
            cases.append((iid, "c6-L2", "was resolved by C1 but not by C6 at round 0"))
        elif c2 and c6 is False:
            cases.append((iid, "c6-L2", "was resolved by C2 (complete spec, same workflow) but not by C6 at round 0"))
    helped = [iid for iid in v["c1"] if v["c1"][iid] is False and (v["c2"].get(iid) or c6_0.get(iid))]
    results = []
    client = None
    if not a.no_judge and cases:
        load_env_file(HERE / ".env")
        import anthropic

        client = anthropic.Anthropic(max_retries=6, timeout=900.0)
    for iid, label, comparison in cases:
        roll = rollout_dir(run, label, iid)
        if roll is None:
            continue
        d = dossier(roll, iid, label)
        row = {"instance_id": iid, "condition": label, "comparison": comparison, "rollout": str(roll)}
        if client is not None:
            resp = client.messages.create(
                model=JUDGE_MODEL,
                max_tokens=6000,
                messages=[{"role": "user", "content": JUDGE_PROMPT.format(comparison=comparison, dossier=d)}],
                output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
            )
            row.update(json.loads(next(b.text for b in resp.content if b.type == "text")))
        results.append(row)
    (run / "triage.json").write_text(json.dumps({"discordant": results, "workflow_helped": helped}, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# Triage: {a.run}", "", f"- discordant failures: {len(results)}", f"- workflow helped (C1 failed, C2 or C6 resolved): {helped}", ""]
    for r in results:
        lines.append(f"- **{r['instance_id'][9:60]}** ({r['condition']}): {r.get('cause', '-')}. {r.get('evidence', '')} {('Fix: ' + r['fix']) if r.get('fix') else ''}")
    (run / "triage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
