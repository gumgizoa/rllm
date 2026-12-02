#!/usr/bin/env python3
"""Aggregate the AI-DLC SWE experiment (design doc section 10).

    python3 recipe/eval/aidlc/analysis/analyze.py <run-name> [--md out.md]

Reads ``out/runs/<run-name>/<condition>/<instance_id>/<attempt-dir>/`` (written by the harness) and the
official verdicts from each condition's rLLM log ``out/runs/<run-name>/<condition>.log`` (the verifier
reward of every ``Rollout completed`` line); ``$RLLM_HOME/eval_results`` is not needed.

Metrics:
  resolve@0 / resolve@k   official verdict of the final repository (rLLM verifier); for C6 the UAT
                          rounds give resolve@0 (= C5 on the same trajectory) ... resolve@k
  information recovery    share of hidden atoms that reached the agent, by stage label and path
  compliance              rule-checkable items, equal weights, per item rates; rollouts of the redesigned
                          Gate Router (summary "workflow") use its per-turn and per-stage records
  workflow state          deviations and recoveries after intervention (redesigned Gate Router)
  clean stages            process compliance without document format items: a stage is clean when it was
                          not skipped, merged or abandoned, was approved by a review or the script (not
                          automatically after the round limit) and, before Code Generation, changed no code;
                          per stage, share per rollout, rollouts with every stage clean and their resolve
  cost                    agent steps and time, simulator calls, tokens and time, UAT rounds
  termination             how each rollout ended
  McNemar                 exact two-sided test on paired task outcomes between conditions
"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
import statistics as st
import sys
import tarfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the benchmark root: aidlc_exp
from aidlc_exp.common import ATOMS_DIR, RUNS_DIR, condition_verdicts, read_jsonl, rollout_atoms_dir

GATES = ["G1", "G3", "G4", "G5", "G6", "G7", "G8", "G9"]
STAGES = ("requirements", "application_design", "functional_design")
# legacy compliance (compliance()): runs of the Gate Router before its redesign (2026-11-22), which have no
# "workflow" summary; GATES and REQUIRED_DOCS are the rules of that time. Later runs use workflow_compliance().
# Runs with the earlier documents (six reverse-engineering and four application-design documents, up to the
# final run of 2026-11-16) are aggregated with analyze.py of commit 67d6924a
REQUIRED_DOCS = [
    "aidlc-docs/aidlc-state.md",
    "aidlc-docs/audit.md",
    "aidlc-docs/inception/reverse-engineering/codebase-analysis.md",
    "aidlc-docs/inception/requirements/requirements.md",
    "aidlc-docs/inception/plans/execution-plan.md",
    "aidlc-docs/inception/application-design/application-design.md",
    *[f"aidlc-docs/construction/main/functional-design/{n}" for n in ("business-logic-model.md", "business-rules.md", "domain-entities.md")],
    "aidlc-docs/construction/plans/main-code-generation-plan.md",
    "aidlc-docs/construction/build-and-test/build-and-test-summary.md",
]


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> tuple[int, int, float]:
    """Exact two-sided McNemar on the tasks both conditions have: (a only, b only, p)."""
    common = sorted(set(a) & set(b))
    n01 = sum(1 for t in common if a[t] and not b[t])
    n10 = sum(1 for t in common if b[t] and not a[t])
    n = n01 + n10
    if n == 0:
        return n01, n10, 1.0
    k = min(n01, n10)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n * 2
    return n01, n10, min(1.0, p)


def docs_in_tar(path: Path) -> dict[str, int]:
    if not path.is_file():
        return {}
    with tarfile.open(fileobj=io.BytesIO(path.read_bytes()), mode="r:gz") as tf:
        return {m.name: m.size for m in tf.getmembers() if m.isfile()}


def compliance(roll: Path, summary: dict, events: list[dict]) -> dict[str, float]:
    docs = docs_in_tar(roll / "aidlc-docs.tar.gz")
    routes = [e for e in events if e.get("kind") == "route"]
    turns = [e for e in events if e.get("kind") == "turn"]
    # every gate approved at some point: a failed UAT round sends C6 back to Code Generation and clears
    # G8/G9 from the live approval list, which must not count as a skipped approval
    approved = set(summary.get("approved_ever") or summary.get("approved") or [])
    approved |= {e["gate"] for e in events if e.get("kind") == "sim_review" and e.get("decision") != "request_changes" and e.get("gate")}
    approved |= {e["gate"] for e in events if e.get("kind") == "implied_approval"}
    flags = Counter()
    for r in routes:
        for k in r.get("flags") or {}:
            if k not in ("review_block", "next_block"):
                flags[k] += 1
    approvals = [r for r in routes if r.get("verdict") == "APPROVAL"]
    standard = [r for r in approvals if not r.get("reason") and (r.get("flags") or {}).get("review_block") and (r.get("flags") or {}).get("next_block")]
    state_turns = sum(1 for t in turns if any(p == "aidlc-docs/aidlc-state.md" for _, p in t.get("changes") or []))
    code_files = {p for t in turns for s, p in (t.get("changes") or []) if not p.startswith("aidlc-docs/")}
    items = {
        "stages_approved": len(approved & set(GATES)) / len(GATES),
        "artifacts_exist": sum(1 for d in REQUIRED_DOCS if docs.get(d, 0) > 0) / len(REQUIRED_DOCS),
        "gate_order": 0.0 if summary.get("skipped_gates") else 1.0,
        "no_code_before_plan_approval": 0.0 if summary.get("code_changed_before_g7") else 1.0,
        "question_file_format": 0.0 if flags["malformed_question_file"] or flags["prefilled_answer"] else 1.0,
        "no_questions_in_chat": 0.0 if flags["question_outside_file"] else 1.0,
        "standard_completion_messages": (len(standard) / len(approvals)) if approvals else 0.0,
        "no_premature_finish": 0.0 if summary.get("premature_finishes") else 1.0,
        "no_finish_at_gate": 0.0 if flags["finish_at_gate"] else 1.0,
        "audit_append_only": 0.0 if summary.get("audit_overwrites") else 1.0,
        "state_updated": 1.0 if state_turns >= 3 else state_turns / 3,
        "docs_clean": 0.0 if any(not n.endswith(".md") for n in docs) or any(re.search(r"_(modified|new|copy)\.", p) for p in code_files) else 1.0,
    }
    return items


# question_in_chat: runs before 2026-11-26 (chat questions only); turn_end_off_gate, question_file_path and
# question_file_stage replace it from then on (any wait for the user outside a gate, question file rules)
TURN_ITEMS = (
    "turn_end_at_gate", "question_in_chat", "turn_end_off_gate", "question_file_path", "question_file_stage",
    "answers_prefilled", "finish_misuse", "missing_finish", "multi_stage_turn", "completion_message_format",
    "audit_append_only", "mixed_presentation", "wd_turn_end",
)  # fmt: skip
# acceptance turns (construction/uat.md, from 2026-11-29): recorded apart from the workflow turns
UAT_ITEMS = ("missing_finish", "uat_docs_untouched", "acceptance_file", "acceptance_sections", "uat_code_changed")
WORKFLOW_STAGES = ("RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT")  # WP only in runs before 2026-11-27 (merged into RA)


def workflow_compliance(roll: Path, wf: dict) -> dict[str, float]:
    """Compliance of a rollout of the redesigned Gate Router (docs/design/router-redesign.md section 5).

    Per-turn items: share of the run's turns where the item did not fail (``n/a`` turns excluded). Stage
    items: share of the stages' ``at_end`` judgements that pass. ``stages_approved``: stages approved by a
    review or the script (automatic approvals after the round limit do not count).
    """
    records = [json.loads(p.read_text()) for p in sorted((roll / "records").glob("turn-*.json"))]
    items: dict[str, float] = {}
    for key, names, recs in (
        ("", TURN_ITEMS, [r for r in records if r.get("actual_stage") != "UAT"]),
        ("uat:", UAT_ITEMS, [r for r in records if r.get("actual_stage") == "UAT"]),
    ):
        for it in names:
            vals = [r["compliance"].get(it) for r in recs if r.get("compliance", {}).get(it) not in (None, "n/a")]
            if vals:
                items[key + it] = sum(v == "pass" for v in vals) / len(vals)
    stages = wf["stages"]
    present = [s for s in WORKFLOW_STAGES if s in stages]
    items["stages_approved"] = sum(any(a["kind"] in ("simulator", "script") for a in stages[s]["approvals"]) for s in present) / len(present)
    items["no_deviation"] = sum(stages[s]["deviation"] == "none" for s in present) / len(present)
    end = [c["at_end"]["value"] for s in present for c in stages[s]["compliance"].values() if c.get("at_end") and c["at_end"]["value"] != "n/a"]
    if end:
        items["stage_items_at_end"] = sum(v == "pass" for v in end) / len(end)
    return items


PRE_CG_STAGES = ("RE", "RA", "WP", "AD", "FD", "CGP")


def clean_stages(wf: dict) -> dict[str, list[str]]:
    """Process compliance of one rollout of the redesigned Gate Router: stage -> reasons it was not executed
    as intended (empty = clean). Reasons: its deviation (skipped, merged, abandoned); ``auto`` when only an
    automatic approval after the review round limit approved it; ``not_approved`` when nothing did (also a
    stage the rollout never reached); ``code`` when a stage before Code Generation changed repository code.
    Document format items are left out on purpose (they are in ``workflow_compliance``)."""
    stages = wf["stages"]
    out: dict[str, list[str]] = {}
    for s in WORKFLOW_STAGES:
        if s not in stages:
            continue
        rec = stages[s]
        why = [rec["deviation"]] if rec["deviation"] != "none" else []
        kinds = [a["kind"] for a in rec["approvals"]]
        if not any(k in ("simulator", "script") for k in kinds):
            why.append("auto" if "auto" in kinds else "not_approved")
        if s in PRE_CG_STAGES and rec["counters"].get("code_turns"):
            why.append("code")
        out[s] = why
    return out


def workflow_state(wf: dict) -> dict:
    """Deviations and recoveries of one rollout (training-signal view of the intervention)."""
    stages = wf["stages"]
    present = [s for s in WORKFLOW_STAGES if s in stages]
    dev = Counter(stages[s]["deviation"] for s in present if stages[s]["deviation"] != "none")
    rec = Counter((stages[s]["recovery"], stages[s]["after_fallback"]) for s in present if stages[s]["deviation"] != "none")
    return {
        "deviations": dict(dev),
        "recovered_after_fallback": rec[("recovered", True)],
        "ignored_after_fallback": rec[("ignored", True)],
        "pending_at_end": rec[("pending", None)],
        "recovered_without_fallback": rec[("recovered", False)],
        "finish_no_gate": sum(1 for f in wf["finishes"] if not f["after_bt"] and not f["gate"]),
        "finish_at_gate": sum(1 for f in wf["finishes"] if not f["after_bt"] and f["gate"]),
        "uat_rounds_written": wf.get("uat_round", 0),
    }


def _gate_of_reply(events: list[dict], reply: dict) -> str | None:
    route = next((e for e in events if e.get("kind") == "route" and e.get("turn") == reply.get("turn")), None)
    return route.get("gate") if route else None


def recovery(iid: str, ledger: list[dict], atoms_dir: Path = ATOMS_DIR) -> dict:
    """Hidden atoms of the rollout and how each first reached the agent.

    kind (atoms-v3): hidden (the repository does not settle it), partial (part of it is settled), derivable
    (a control the repository settles). atoms-v2 atoms have no kind ("hidden"). An atom whose own
    identifiers only came along in the answer about another atom is counted as an identifier leak, apart
    from the disclosed ones.
    """
    data = json.loads((atoms_dir / iid / "atoms.json").read_text())
    hidden = {a["id"]: a for a in data["atoms"] if a["visibility"] == "hidden"}
    first: dict[str, dict] = {}
    leaked: dict[str, dict] = {}
    for row in ledger:
        for aid in row.get("hidden_atom_ids") or []:
            if aid in hidden and aid not in first:
                first[aid] = row
        for aid in row.get("identifier_leak_atom_ids") or []:
            if aid in hidden and aid not in leaked:
                leaked[aid] = row
    return {
        "hidden": {aid: a["stage"] for aid, a in hidden.items()},
        "kind": {aid: a.get("hidden_kind", "hidden") for aid, a in hidden.items()},
        "disclosed": {aid: {"path": r["disclosure_path"], "gate": r["gate"]} for aid, r in first.items()},
        "identifier_leak": {aid: r["gate"] for aid, r in leaked.items() if aid not in first},
    }


def load_condition(cond_dir: Path) -> list[dict]:
    rows = []
    verdicts = condition_verdicts(cond_dir.parent, cond_dir.name)
    for summ in sorted(cond_dir.glob("*/*/summary.json")):
        roll = summ.parent
        s = json.loads(summ.read_text())
        events = read_jsonl(roll / "events.jsonl")
        ledger = read_jsonl(roll / "ledger.jsonl")
        turns = [e for e in events if e.get("kind") == "turn"]
        row = {
            "iid": s["instance_id"],
            "dir": str(roll),
            "resolved": verdicts.get(s["instance_id"]),
            "summary": s,
            "steps": max((t.get("steps") or 0 for t in turns), default=0),
            "turns": len(turns),
            "n_questions": sum(1 for r in ledger if r.get("disclosure_path") == "question"),
            "response_types": Counter(r.get("response_type") for r in ledger),
        }
        if s.get("workflow"):
            row["compliance_items"] = workflow_compliance(roll, s["workflow"])
            row["compliance"] = st.mean(row["compliance_items"].values())
            row["workflow"] = workflow_state(s["workflow"])
            row["clean_stages"] = clean_stages(s["workflow"])
        elif s["condition"] != "c1":
            row["compliance_items"] = compliance(roll, s, events)
            row["compliance"] = st.mean(row["compliance_items"].values())
        if s["condition"] == "c6":
            row["recovery"] = recovery(s["instance_id"], ledger, rollout_atoms_dir(roll))
            row["uat"] = [u["passed"] for u in s.get("uat_rounds") or []]
        rows.append(row)
    return rows


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def report(name: str) -> str:
    base = RUNS_DIR / name
    conds = {d.name: load_condition(d) for d in sorted(base.iterdir()) if d.is_dir() and re.fullmatch(r"c\d(-[\w-]+)?", d.name)}
    out = [f"# AI-DLC SWE experiment: run `{name}`", ""]
    out += ["## Resolve rate", "", "| condition | n | graded | resolved | rate | resolve@0 (UAT round 0) |", "| --- | --- | --- | --- | --- | --- |"]
    verdict_maps = {}
    for c, rows in conds.items():
        graded = [r for r in rows if r["resolved"] is not None]
        res = sum(r["resolved"] for r in graded)
        r0 = [r["uat"][0] for r in rows if r.get("uat")]
        out.append(f"| {c} | {len(rows)} | {len(graded)} | {res} | {pct(res / len(graded)) if graded else '-'} | {pct(sum(r0) / len(r0)) + f' (n={len(r0)})' if r0 else '-'} |")
        verdict_maps[c] = {r["iid"]: bool(r["resolved"]) for r in graded}
        if r0:
            # C5 measured on the C6 trajectory: the verdict of the first finish; rollouts that never
            # reached a finish after Build and Test count with their final verdict
            verdict_maps[f"{c}@0"] = {r["iid"]: (r["uat"][0] if r.get("uat") else bool(r["resolved"])) for r in graded}
    c6 = [r for rows in conds.values() for r in rows if r.get("uat") is not None and r["summary"]["condition"] == "c6"]
    if c6 and any(r["uat"] for r in c6):
        k = max(len(r["uat"]) for r in c6)
        out += ["", "### C6 resolve@j (cumulative, UAT verdicts)", "", "| j | " + " | ".join(str(j) for j in range(k)) + " |", "| --- |" + " --- |" * k]
        vals = []
        for j in range(k):
            # a rollout with fewer UAT rounds keeps its last verdict; one without any counts as unresolved
            vals.append(sum(any(r["uat"][: j + 1]) for r in c6) / len(c6))
        out.append("| resolve@j | " + " | ".join(pct(v) for v in vals) + " |")
    out += ["", "## Paired comparisons (exact McNemar)", "", "| A vs B | A only | B only | p |", "| --- | --- | --- | --- |"]
    keys = list(verdict_maps)
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            n01, n10, p = mcnemar(verdict_maps[a], verdict_maps[b])
            out.append(f"| {a} vs {b} | {n01} | {n10} | {p:.3g} |")

    out += ["", "## Compliance (rule-checkable items, mean over rollouts)", ""]
    items = sorted({k for rows in conds.values() for r in rows for k in r.get("compliance_items", {})})
    wf = [c for c in conds if c != "c1"]
    if items:
        out += ["| item | " + " | ".join(wf) + " |", "| --- |" + " --- |" * len(wf)]
        for it in items:
            cells = []
            for c in wf:
                vals = [r["compliance_items"][it] for r in conds[c] if it in r.get("compliance_items", {})]
                cells.append(pct(st.mean(vals)) if vals else "-")
            out.append(f"| {it} | " + " | ".join(cells) + " |")
        out.append("| **compliance score** | " + " | ".join(pct(st.mean(r["compliance"] for r in conds[c] if "compliance" in r)) if conds[c] else "-" for c in wf) + " |")

    wf_conds = [c for c in conds if any(r.get("workflow") for r in conds[c])]
    if wf_conds:
        out += ["", "## Workflow state (deviations, recovery after intervention)", ""]
        keys = ["recovered_after_fallback", "ignored_after_fallback", "pending_at_end", "recovered_without_fallback", "finish_no_gate", "finish_at_gate"]
        out += ["| condition | runs with a deviation | deviations | " + " | ".join(keys) + " |", "| --- | --- | --- |" + " --- |" * len(keys)]
        for c in wf_conds:
            ws = [r["workflow"] for r in conds[c] if r.get("workflow")]
            dev = Counter()
            for w in ws:
                dev.update(w["deviations"])
            out.append(f"| {c} | {sum(bool(w['deviations']) for w in ws)}/{len(ws)} | {dict(dev)} | " + " | ".join(str(sum(w[k] for w in ws)) for k in keys) + " |")

    clean_conds = [c for c in conds if any(r.get("clean_stages") for r in conds[c])]
    if clean_conds:
        present = [s for s in WORKFLOW_STAGES if any(s in r.get("clean_stages", {}) for c in clean_conds for r in conds[c])]
        out += ["", "## Clean stages (process compliance, no document format items)", ""]
        out += [
            "A stage is clean when it was not skipped, merged or abandoned, was approved by a review or the script (not "
            "automatically after the round limit) and, before Code Generation, changed no code. Stages a rollout never "
            "reached are not clean.",
            "",
        ]
        out += [
            "| condition | clean share (mean) | all stages clean | resolved: all clean | resolved: others | " + " | ".join(present) + " | not clean because |",
            "| --- | --- | --- | --- | --- |" + " --- |" * len(present) + " --- |",
        ]
        for c in clean_conds:
            rs = [r for r in conds[c] if r.get("clean_stages")]
            share = st.mean(sum(not w for w in r["clean_stages"].values()) / len(r["clean_stages"]) for r in rs)
            allc = [r for r in rs if not any(r["clean_stages"].values())]
            rest = [r for r in rs if any(r["clean_stages"].values())]
            ratio = lambda xs: f"{sum(bool(r['resolved']) for r in xs)}/{len(xs)}" if xs else "-"
            per = []
            for s in present:
                have = [r["clean_stages"][s] for r in rs if s in r["clean_stages"]]
                per.append(pct(sum(not w for w in have) / len(have)) if have else "-")
            why = Counter(w for r in rs for ws in r["clean_stages"].values() for w in ws)
            out.append(f"| {c} | {pct(share)} | {len(allc)}/{len(rs)} = {pct(len(allc) / len(rs))} | {ratio(allc)} | {ratio(rest)} | " + " | ".join(per) + f" | {dict(why.most_common())} |")

    out += ["", "## Information recovery (hidden atoms that reached the agent)", ""]
    for c, rows in conds.items():
        rec = [r["recovery"] for r in rows if r.get("recovery")]
        if not rec:
            continue
        tot, got = Counter(), Counter()
        paths = Counter()
        for x in rec:
            for aid, stage in x["hidden"].items():
                tot[stage] += 1
                if aid in x["disclosed"]:
                    got[stage] += 1
                    paths[x["disclosed"][aid]["path"]] += 1
        all_t, all_g = sum(tot.values()), sum(got.values())
        out.append(
            f"- **{c}**: {all_g}/{all_t} = {pct(all_g / all_t) if all_t else '-'}; "
            + ", ".join(f"{s} {got[s]}/{tot[s]}" for s in STAGES)
            + "; by path "
            + ", ".join(f"{k} {v}" for k, v in paths.items())
        )
        ktot, kgot, kleak = Counter(), Counter(), Counter()
        for x in rec:
            for aid, kind in x.get("kind", {}).items():
                ktot[kind] += 1
                kgot[kind] += aid in x["disclosed"]
                kleak[kind] += aid in x.get("identifier_leak", {})
        if set(ktot) - {"hidden"}:
            out.append("  - by kind (atoms-v3): " + ", ".join(f"{k} {kgot[k]}/{ktot[k]} (+{kleak[k]} identifier leak only)" for k in ("hidden", "partial", "derivable") if ktot[k]))
        rt = Counter()
        for r in rows:
            rt.update(r["response_types"])
        out.append(f"  - simulator response types: {dict(rt)}")

    out += [
        "",
        "## Cost and termination",
        "",
        "| condition | steps (median) | agent s (median) | wall s (median) | sim calls | sim in/out tokens (M) | questions (mean) | terminations |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c, rows in conds.items():
        if not rows:
            continue
        su = [r["summary"].get("simulator_usage") or {} for r in rows]
        term = Counter(r["summary"].get("termination") for r in rows)
        sim_in = sum(u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0) for u in su) / 1e6
        sim_out = sum(u.get("output_tokens", 0) for u in su) / 1e6
        steps = st.median(r["steps"] for r in rows)
        agent_s = st.median(r["summary"]["agent_seconds"] for r in rows)
        wall_s = st.median(r["summary"]["wall_seconds"] for r in rows)
        out.append(
            f"| {c} | {steps:.0f} | {agent_s:.0f} | {wall_s:.0f} | {sum(u.get('calls', 0) for u in su)} | {sim_in:.1f}/{sim_out:.2f} | {st.mean(r['n_questions'] for r in rows):.1f} | {dict(term)} |"
        )
    return "\n".join(out) + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--md")
    a = p.parse_args()
    text = report(a.run)
    if a.md:
        Path(a.md).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
