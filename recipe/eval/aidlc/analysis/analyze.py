#!/usr/bin/env python3
"""Aggregate the AI-DLC SWE experiment (docs/design.md section 10).

    python -m aidlc_exp.analysis.analyze <run-name> [--md out.md]

Reads every condition directory of a run, ``$RLLM_HOME/eval_results/aidlc/<run-name>/<condition>/`` (or a run
directory given as a path): the harness's ``rollouts/<task id>/<session>/`` (summary, turn records, events, ledger)
and the official verdicts from rLLM's ``episodes/`` (``is_correct`` per task and attempt).

Every rollout (task, attempt) is one sample: rates are means over rollouts, and conditions are compared per task.

Metrics:
  resolve rate            official verdict of the final repository (rLLM verifier), mean over rollouts; for C6
                          the UAT rounds give resolve@0 (the verdict before any UAT feedback) ... resolve@k
  information recovery    share of hidden atoms that reached the agent, by stage label and path
  compliance              Gate Router per-turn and per-stage items (docs/gate-router.md section 5), equal
                          weights, per item rates
  workflow state          deviations and recoveries after intervention
  clean stages            process compliance without document format items: a stage is clean when it was
                          not skipped, merged or abandoned, was approved by a review or the script (not
                          automatically after the round limit) and, before Code Generation, changed no code;
                          per stage, share per rollout, rollouts with every stage clean and their resolve
  process and resolve     the measures tracked over training (process_measures, verified_measures): clean share
                          overall and over the reached stages, how far the rollout got, clean and resolved, the
                          resolve rate with and without every stage clean (also within each task), first-round
                          approvals, code before design, premature finish, merged or skipped stages
  cost                    agent steps and time, simulator calls, tokens and time, UAT rounds
  termination             how each rollout ended
  paired comparison       exact two-sided sign test over the tasks both conditions ran, on each task's resolve rate
                          over its attempts (with one attempt per task this is the exact McNemar test)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics as st
from collections import Counter
from pathlib import Path

from aidlc_exp.common import ATOMS_DIR, condition_verdicts, read_jsonl, results_dir, rollout_atoms_dir

STAGES = ("requirements", "application_design", "functional_design")


def paired_sign_test(a: dict[tuple[str, int], bool], b: dict[tuple[str, int], bool]) -> tuple[int, int, int, float]:
    """Exact two-sided sign test between two conditions over the tasks both ran.

    ``a`` and ``b`` map (task id, attempt) to the verdict. Each task's resolve rate is the mean over its attempts;
    the test counts the tasks where A's rate is higher and where B's is higher (ties drop out). With one attempt per
    task this is the exact McNemar test. Returns (tasks compared, A higher, B higher, p).
    """

    def rates(v: dict[tuple[str, int], bool]) -> dict[str, float]:
        by: dict[str, list[bool]] = {}
        for (task, _), ok in v.items():
            by.setdefault(task, []).append(ok)
        return {task: sum(oks) / len(oks) for task, oks in by.items()}

    ra, rb = rates(a), rates(b)
    common = sorted(set(ra) & set(rb))
    a_hi = sum(1 for t in common if ra[t] > rb[t])
    b_hi = sum(1 for t in common if rb[t] > ra[t])
    n = a_hi + b_hi
    if n == 0:
        return len(common), a_hi, b_hi, 1.0
    p = sum(math.comb(n, i) for i in range(min(a_hi, b_hi) + 1)) / 2**n * 2
    return len(common), a_hi, b_hi, min(1.0, p)


TURN_ITEMS = (
    "turn_end_at_gate", "turn_end_off_gate", "question_file_path", "question_file_stage",
    "answers_prefilled", "finish_misuse", "missing_finish", "multi_stage_turn", "completion_message_format",
    "audit_append_only", "mixed_presentation", "wd_turn_end",
)  # fmt: skip
# acceptance turns (construction/uat.md): recorded apart from the workflow turns
UAT_ITEMS = ("missing_finish", "uat_docs_untouched", "acceptance_file", "acceptance_sections", "uat_code_changed")
WORKFLOW_STAGES = ("RE", "RA", "AD", "FD", "CGP", "CG", "BT")


def workflow_compliance(roll: Path, wf: dict) -> dict[str, float]:
    """Compliance of a rollout (docs/gate-router.md section 5).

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


PRE_CG_STAGES = ("RE", "RA", "AD", "FD", "CGP")


def clean_stages(wf: dict) -> dict[str, list[str]]:
    """Process compliance of one rollout: stage -> reasons it was not executed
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


def process_measures(wf: dict) -> dict[str, float]:
    """Process measures of one rollout, the numbers tracked over training (rollout values; a run reports their means).

    Clean stages (``clean_stages``):
      all_clean            1 when every workflow stage is clean
      clean_share          clean stages / workflow stages; a stage the rollout never reached is not clean, so this
                           mixes how far the rollout got with how well it followed the workflow
      stages_reached       how far it got: stages up to the furthest one it worked on or left behind (a skipped
                           stage before it counts as reached) / workflow stages
      clean_share_reached  how well it followed the workflow where it got: clean stages / reached stages (absent
                           when no stage was reached)
    Mechanism:
      first_round_approval reviewed stages approved by the simulator or the script in their first review round /
                           reviewed stages (absent when nothing was reviewed)
      auto_approved        stages approved only automatically after the review round limit / workflow stages
      code_before_design   1 when a stage before Code Generation changed repository code
    Shortcuts (lower is better):
      premature_finish     1 when the agent called finish before Build and Test was approved
      merged_or_skipped    stages merged into another or skipped / workflow stages
    Cost:
      review_rounds        review rounds over all stages
    """
    stages = wf["stages"]
    clean = clean_stages(wf)
    present = list(clean)
    n = len(present)
    out: dict[str, float] = {"all_clean": float(not any(clean.values())), "clean_share": sum(not why for why in clean.values()) / n}
    worked = [i for i, s in enumerate(present) if stages[s]["progress"] != "not_started" or stages[s]["deviation"] != "none"]
    reached = present[: max(worked) + 1] if worked else []
    out["stages_reached"] = len(reached) / n
    if reached:
        out["clean_share_reached"] = sum(not clean[s] for s in reached) / len(reached)
    reviewed = [s for s in present if stages[s]["counters"].get("review_rounds", 0) >= 1]
    if reviewed:
        first = [s for s in reviewed if stages[s]["counters"]["review_rounds"] == 1 and any(a["kind"] in ("simulator", "script") for a in stages[s]["approvals"])]
        out["first_round_approval"] = len(first) / len(reviewed)
    out["auto_approved"] = sum("auto" in why for why in clean.values()) / n
    out["code_before_design"] = float(any("code" in clean[s] for s in PRE_CG_STAGES if s in clean))
    out["premature_finish"] = float(any(not f["after_bt"] for f in wf["finishes"]))
    out["merged_or_skipped"] = sum(stages[s]["deviation"] in ("merged", "skipped") for s in present) / n
    out["review_rounds"] = float(sum(stages[s]["counters"].get("review_rounds", 0) for s in present))
    return out


def verified_measures(all_clean: bool, clean_share: float, resolved: bool) -> dict[str, float]:
    """Measures that combine the process with the verdict (rollout values; a run reports their means).

    clean_and_resolved         1 when every stage is clean and the task is resolved: rises only when both do
    resolved_if_all_clean      the verdict, present only on rollouts with every stage clean: its mean is the resolve
                               rate of those rollouts
    resolved_if_not_all_clean  the verdict, present only on the other rollouts
    clean_share_if_resolved    clean_share, present only on resolved rollouts (and ``_if_unresolved``): the
                               continuous counterpart of the two above
    The gap between each pair says whether following the workflow goes with resolving.
    """
    out = {"clean_and_resolved": float(all_clean and resolved)}
    out["resolved_if_all_clean" if all_clean else "resolved_if_not_all_clean"] = float(resolved)
    out["clean_share_if_resolved" if resolved else "clean_share_if_unresolved"] = clean_share
    return out


def within_task_gap(rows: list[dict]) -> tuple[float, int] | None:
    """Resolve rate of all-clean rollouts minus that of the others, within each task that has both, averaged over
    those tasks: the clean/resolve link with task difficulty held fixed. Returns (gap, tasks) or None."""
    by: dict[str, dict[bool, list[bool]]] = {}
    for r in rows:
        if r.get("process") and r["resolved"] is not None:
            by.setdefault(r["iid"], {True: [], False: []})[bool(r["process"]["all_clean"])].append(bool(r["resolved"]))
    gaps = [st.mean(g[True]) - st.mean(g[False]) for g in by.values() if g[True] and g[False]]
    return (st.mean(gaps), len(gaps)) if gaps else None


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


def recovery(iid: str, ledger: list[dict], atoms_dir: Path = ATOMS_DIR) -> dict:
    """Hidden atoms of the rollout and how each first reached the agent.

    kind: hidden (the repository does not settle it), partial (part of it is settled), derivable (a control the
    repository settles). An atom whose own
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
    verdicts = condition_verdicts(cond_dir)
    for summ in sorted(cond_dir.glob("rollouts/*/*/summary.json")):
        roll = summ.parent
        s = json.loads(summ.read_text())
        events = read_jsonl(roll / "events.jsonl")
        ledger = read_jsonl(roll / "ledger.jsonl")
        turns = [e for e in events if e.get("kind") == "turn"]
        # session directory attempt<k>-<time>: the rLLM attempt of this rollout
        attempt = int(m.group(1)) if (m := re.match(r"attempt(\d+)", roll.name)) else 0
        row = {
            "iid": s["instance_id"],
            "attempt": attempt,
            "dir": str(roll),
            "resolved": verdicts.get((s["instance_id"], attempt)),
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
            row["process"] = process_measures(s["workflow"])
        if s["condition"] == "c6":
            row["recovery"] = recovery(s["instance_id"], ledger, rollout_atoms_dir(roll))
            row["uat"] = [u["passed"] for u in s.get("uat_rounds") or []]
        rows.append(row)
    return rows


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def report(name: str) -> str:
    # a run name under $RLLM_HOME/eval_results/aidlc/, or the path of a run directory
    base = Path(name) if Path(name).is_dir() else results_dir() / name
    conds = {d.name: load_condition(d) for d in sorted(base.iterdir()) if (d / "rollouts").is_dir()}
    out = [f"# AI-DLC SWE experiment: run `{name}`", ""]
    out += ["## Resolve rate (mean over rollouts)", "", "| condition | tasks | rollouts | graded | resolved | rate | resolve@0 (UAT round 0) |", "| --- | --- | --- | --- | --- | --- | --- |"]
    verdict_maps = {}
    for c, rows in conds.items():
        graded = [r for r in rows if r["resolved"] is not None]
        res = sum(r["resolved"] for r in graded)
        r0 = [r["uat"][0] for r in rows if r.get("uat")]
        rate = pct(res / len(graded)) if graded else "-"
        rate0 = pct(sum(r0) / len(r0)) + f" (n={len(r0)})" if r0 else "-"
        out.append(f"| {c} | {len({r['iid'] for r in rows})} | {len(rows)} | {len(graded)} | {res} | {rate} | {rate0} |")
        verdict_maps[c] = {(r["iid"], r["attempt"]): bool(r["resolved"]) for r in graded}
        if r0:
            # resolve@0 on the C6 trajectory: the verdict of the first finish; rollouts that never
            # reached a finish after Build and Test count with their final verdict
            verdict_maps[f"{c}@0"] = {(r["iid"], r["attempt"]): (r["uat"][0] if r.get("uat") else bool(r["resolved"])) for r in graded}
    c6 = [r for rows in conds.values() for r in rows if r.get("uat") is not None and r["summary"]["condition"] == "c6"]
    if c6 and any(r["uat"] for r in c6):
        k = max(len(r["uat"]) for r in c6)
        out += ["", "### C6 resolve@j (cumulative, UAT verdicts)", "", "| j | " + " | ".join(str(j) for j in range(k)) + " |", "| --- |" + " --- |" * k]
        vals = []
        for j in range(k):
            # a rollout with fewer UAT rounds keeps its last verdict; one without any counts as unresolved
            vals.append(sum(any(r["uat"][: j + 1]) for r in c6) / len(c6))
        out.append("| resolve@j | " + " | ".join(pct(v) for v in vals) + " |")
    out += [
        "",
        "## Paired comparisons (exact sign test per task; McNemar with one attempt per task)",
        "",
        "| A vs B | tasks | A higher | B higher | p |",
        "| --- | --- | --- | --- | --- |",
    ]
    keys = list(verdict_maps)
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            n, a_hi, b_hi, p = paired_sign_test(verdict_maps[a], verdict_maps[b])
            out.append(f"| {a} vs {b} | {n} | {a_hi} | {b_hi} | {p:.3g} |")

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

    proc_conds = [c for c in conds if any(r.get("process") for r in conds[c])]
    if proc_conds:
        out += ["", "## Process and resolve (the measures tracked over training, `aidlc/*` in the trainer logs)", ""]
        out += [
            "Means over rollouts (`process_measures`, `verified_measures`). Conditional rates are over the rollouts the "
            "condition holds for (n in brackets). The within-task gap compares all-clean and other rollouts of the same "
            "task, over the tasks that have both.",
            "",
        ]
        cols = [
            "all_clean", "clean_share", "clean_share_reached", "stages_reached", "clean_and_resolved",
            "first_round_approval", "auto_approved", "code_before_design", "premature_finish", "merged_or_skipped", "review_rounds",
        ]  # fmt: skip
        out += [
            "| condition | resolve | " + " | ".join(cols) + " | resolve: all clean | resolve: others | gap | within-task gap |",
            "| --- | --- |" + " --- |" * len(cols) + " --- | --- | --- | --- |",
        ]
        for c in proc_conds:
            rs = [r for r in conds[c] if r.get("process") and r["resolved"] is not None]
            if not rs:
                continue
            for r in rs:
                r["process"].update(verified_measures(bool(r["process"]["all_clean"]), r["process"]["clean_share"], bool(r["resolved"])))
            cells = []
            for k in cols:
                vals = [r["process"][k] for r in rs if k in r["process"]]
                cells.append("-" if not vals else f"{st.mean(vals):.1f}" if k == "review_rounds" else pct(st.mean(vals)))
            clean_r = [r["process"]["resolved_if_all_clean"] for r in rs if "resolved_if_all_clean" in r["process"]]
            other_r = [r["process"]["resolved_if_not_all_clean"] for r in rs if "resolved_if_not_all_clean" in r["process"]]
            cond_rate = lambda xs: f"{pct(st.mean(xs))} (n={len(xs)})" if xs else "-"
            gap = f"{100 * (st.mean(clean_r) - st.mean(other_r)):+.1f} pt" if clean_r and other_r else "-"
            wt = within_task_gap(rs)
            wt_s = f"{100 * wt[0]:+.1f} pt ({wt[1]} tasks)" if wt else "-"
            res = pct(sum(bool(r["resolved"]) for r in rs) / len(rs))
            out.append(f"| {c} | {res} | " + " | ".join(cells) + f" | {cond_rate(clean_r)} | {cond_rate(other_r)} | {gap} | {wt_s} |")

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
            out.append("  - by kind: " + ", ".join(f"{k} {kgot[k]}/{ktot[k]} (+{kleak[k]} identifier leak only)" for k in ("hidden", "partial", "derivable") if ktot[k]))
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
    p.add_argument("run", help="run name under $RLLM_HOME/eval_results/aidlc/, or a run directory")
    p.add_argument("--md")
    a = p.parse_args()
    text = report(a.run)
    if a.md:
        Path(a.md).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
