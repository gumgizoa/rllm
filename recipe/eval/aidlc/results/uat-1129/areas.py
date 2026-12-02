"""Prototype: compliance by area for one rollout (turn items, stage items at end, run items, UAT items)."""
import json, sys, statistics as st
from pathlib import Path

AREA = {
    # turn items (share of turns that pass, n/a excluded)
    "turn_end_at_gate": "flow", "finish_misuse": "flow", "missing_finish": "flow", "multi_stage_turn": "flow", "wd_turn_end": "flow",
    "question_in_chat": "interaction", "turn_end_off_gate": "interaction", "question_file_path": "interaction",
    "question_file_stage": "interaction", "answers_prefilled": "interaction", "mixed_presentation": "interaction",
    "completion_message_format": "interaction",
    "audit_append_only": "records",
    # stage items (at_end, per stage)
    "re_sections": "artifacts", "ra_sections": "artifacts", "ad_sections": "artifacts", "fd_sections": "artifacts",
    "cgp_plan": "artifacts", "bt_sections": "artifacts", "plan_checked": "artifacts",
    "asked_questions": "interaction", "unpresented_questions": "interaction",
    "state_updated": "records",
    "no_code_in_re": "code", "code_before_cgp": "code", "no_duplicate_files": "code", "code_changed": "code",
    # items of runs before the 2026-11-27 diet
    "re_timestamp": "artifacts", "requirements_file": "artifacts", "fd_files": "artifacts", "plan_sections": "artifacts", "code_summary": "artifacts",
    # run items
    "stages_approved": "flow", "no_deviation": "flow",
}
AREAS = ("flow", "interaction", "artifacts", "records", "code", "uat")
STAGES = ("RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT")

def score(roll: Path) -> dict:
    s = json.loads((roll / "summary.json").read_text()); wf = s["workflow"]
    recs = [json.loads(p.read_text()) for p in sorted((roll / "records").glob("turn-*.json"), key=lambda p: int(p.stem[5:]))]
    items = {}  # name -> (area, value, detail)
    for uat in (False, True):
        rs = [r for r in recs if (r.get("actual_stage") == "UAT") == uat]
        names = sorted({k for r in rs for k in (r.get("compliance") or {})})
        for it in names:
            vals = [(r["turn"], r["compliance"][it]) for r in rs if r["compliance"].get(it) not in (None, "n/a")]
            if not vals: continue
            fails = [t for t, v in vals if v != "pass"]
            items[("uat:" if uat else "turn:") + it] = ("uat" if uat else AREA[it], 1 - len(fails) / len(vals), f"{len(vals)-len(fails)}/{len(vals)} turns" + (f", fail t{fails}" if fails else ""))
    stages = wf["stages"]
    by_stage = {}
    for sg in STAGES:
        if sg not in stages: continue
        for it, c in stages[sg]["compliance"].items():
            v = (c.get("at_end") or {}).get("value")
            gate_fail = [g["turn"] for g in c.get("at_gate") or [] if g["value"] not in ("pass", "n/a")]
            by_stage.setdefault(sg, {})[it] = (v, gate_fail)
            if v in (None, "n/a"): continue
            items[f"{sg}:{it}"] = (AREA[it], float(v == "pass"), (c["at_end"].get("detail") or "")[:60] + (f" (gate fail t{gate_fail})" if gate_fail else ""))
    present = [sg for sg in STAGES if sg in stages]
    appr = [sg for sg in present if any(a["kind"] in ("simulator", "script") for a in stages[sg]["approvals"])]
    dev = {sg: stages[sg]["deviation"] for sg in present if stages[sg]["deviation"] != "none"}
    items["run:stages_approved"] = ("flow", len(appr) / len(present), f"{len(appr)}/{len(present)}" + (f", not: {sorted(set(present)-set(appr))}" if len(appr) < len(present) else ""))
    items["run:no_deviation"] = ("flow", 1 - len(dev) / len(present), str(dev) if dev else "")
    area = {a: st.mean(v for ar, v, _ in items.values() if ar == a) for a in AREAS if any(ar == a for ar, _, _ in items.values())}
    return {"term": s["termination"], "items": items, "area": area, "total": st.mean(area.values()), "by_stage": by_stage,
            "flat_old": None}

if __name__ == "__main__":
    for p in sys.argv[1:]:
        r = score(Path(p)); print(json.dumps({"term": r["term"], "area": r["area"], "total": r["total"]}))
