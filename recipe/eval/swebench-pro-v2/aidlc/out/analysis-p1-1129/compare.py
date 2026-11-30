"""9B before/after the P1 instruction prefix: resolve (C2, C6, C6 before UAT) and workflow compliance.

old = full-qwen35-9b-1126 (+ its rerun of infra-error rollouts, which replace the originals),
new = full-qwen35-9b-p1-1129. 106 tasks of out/atoms-v3/c6-task-indices.txt. Writes compare.json.
Run: RLLM_HOME=... .venv/bin/python out/analysis-p1-1129/compare.py
"""
import json, sys, statistics as st
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "out/analysis-uat-1129"))
from common import condition_verdicts
from areas import score
RUNS = HERE / "out/runs"
RUNSETS = {"old": ["full-qwen35-9b-1126", "full-qwen35-9b-1126-rerun"], "new": ["full-qwen35-9b-p1-1129"]}
STAGES = ("RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT")
FALLBACKS = ("skip_fallback", "finish_fallback", "state_fallback", "finish_needed", "awaiting_user")


def rollouts(run, lab):
    out = {}
    for name in RUNSETS[run]:
        v = condition_verdicts(RUNS / name, lab)
        for summ in sorted((RUNS / name / lab).glob("*/*/summary.json")):
            s = json.loads(summ.read_text())
            out[s["instance_id"]] = (summ.parent, s, v.get(s["instance_id"]))
    return out


def turn1_code(roll):
    for line in (roll / "events.jsonl").open():
        e = json.loads(line)
        if e.get("kind") == "turn" and e.get("turn") == 1:
            return any(not p.startswith("aidlc-docs") for _, p in (e.get("changes") or []))
    return False


def analyse(run, lab):
    R = rollouts(run, lab); n = len(R)
    res = {"n": n, "resolved": sum(bool(v) for _, _, v in R.values())}
    if lab.startswith("c6"):
        res["before_uat"] = sum(bool(s.get("uat_rounds")) and bool(s["uat_rounds"][0]["passed"]) for _, s, _ in R.values())
        res["reached_uat"] = sum(bool(s.get("uat_rounds")) for _, s, _ in R.values())
    m = Counter(); turn_items = {}; stage_items = {}; areas = []; replies = Counter(); terms = Counter()
    for roll, s, _ in R.values():
        wf = s["workflow"]; stg = {k: v for k, v in wf["stages"].items() if k in STAGES}
        terms[s["termination"]] += 1
        m["turn1_code"] += turn1_code(roll)
        m["code_before_cgp"] += bool(wf.get("code_before_cgp"))
        devs = [k for k, v in stg.items() if v["deviation"] != "none"]
        m["any_deviation"] += bool(devs); m["stages"] += len(stg); m["deviated"] += len(devs)
        m["skipped"] += sum(v["deviation"] == "skipped" for v in stg.values())
        m["merged"] += sum(v["deviation"] == "merged" for v in stg.values())
        m["abandoned"] += sum(v["deviation"] == "abandoned" for v in stg.values())
        m["recovered"] += sum(stg[k]["recovery"] == "recovered" for k in devs)
        m["ignored"] += sum(stg[k]["recovery"] == "ignored" for k in devs)
        m["bt_approved"] += any(a["kind"] in ("simulator", "script") for a in stg.get("BT", {}).get("approvals", []))
        for p in sorted((roll / "records").glob("turn-*.json")):
            r = json.loads(p.read_text())
            if r.get("actual_stage") == "UAT":
                continue
            rp = r.get("reply"); replies[rp.get("type") if isinstance(rp, dict) else rp] += 1
            for it, val in (r.get("compliance") or {}).items():
                if val in (None, "n/a"): continue
                c = turn_items.setdefault(it, [0, 0]); c[1] += 1; c[0] += val == "pass"
        for k, v in stg.items():
            for it, c in v["compliance"].items():
                val = (c.get("at_end") or {}).get("value")
                if val in (None, "n/a"): continue
                x = stage_items.setdefault(f"{k}:{it}", [0, 0]); x[1] += 1; x[0] += val == "pass"
        try:
            areas.append(score(roll))
        except Exception as e:  # noqa: BLE001
            print("area skip", roll.name, e)
    res["terms"] = dict(terms)
    res["metrics"] = dict(m); res["replies"] = dict(replies)
    res["fallbacks_per_rollout"] = round(sum(replies[f] for f in FALLBACKS) / n, 2)
    res["turn_items"] = {k: [a, b, round(a / b, 3)] for k, (a, b) in sorted(turn_items.items())}
    res["stage_items"] = {k: [a, b, round(a / b, 3)] for k, (a, b) in sorted(stage_items.items())}
    res["area_mean"] = {a: round(st.mean(x["area"][a] for x in areas if a in x["area"]), 3) for a in ("flow", "interaction", "artifacts", "records", "code")}
    res["total_mean"] = round(st.mean(x["total"] for x in areas), 3)
    return res


if __name__ == "__main__":
    out = {run: {lab: analyse(run, lab) for lab in ("c2-on", "c6-L2-on")} for run in RUNSETS}
    (Path(__file__).parent / "compare.json").write_text(json.dumps(out, indent=1))
    for run in out:
        for lab, r in out[run].items():
            print(run, lab, {k: r[k] for k in ("n", "resolved", "before_uat", "reached_uat", "total_mean", "fallbacks_per_rollout") if k in r})
