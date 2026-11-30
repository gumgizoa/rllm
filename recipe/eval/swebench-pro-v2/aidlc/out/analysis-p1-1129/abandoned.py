"""Why abandoned stages increased: a stage is abandoned when it got a change request and the agent then
presented a later stage without the stage being approved (workflow.py deviation). Per run/condition:
opportunity (stages with >=1 change request), abandonment rate, which stage, rounds of change requests
before it, where the agent jumped, the last change request, and the recovery."""
import json, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]; RUNS = HERE / "out/runs"
RUNSETS = {"old": ["full-qwen35-9b-1126", "full-qwen35-9b-1126-rerun"], "new": ["full-qwen35-9b-p1-1129"]}
STAGES = ("RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT")

def rolls(run, lab):
    out = {}
    for name in RUNSETS[run]:
        for summ in sorted((RUNS / name / lab).glob("*/*/summary.json")):
            s = json.loads(summ.read_text()); out[s["instance_id"]] = (summ.parent, s)
    return out

def rec(roll, t):
    p = roll / "records" / f"turn-{t}.json"
    return json.loads(p.read_text()) if p.exists() else {}

cases = []
for run in RUNSETS:
    for lab in ("c2-on", "c6-L2-on"):
        R = rolls(run, lab); opp = Counter(); ab = Counter(); dev_before = Counter()
        for roll, s in R.values():
            st = s["workflow"]["stages"]
            for k in STAGES:
                if k not in st: continue
                v = st[k]; cr = v["counters"]["change_requests"]
                if cr: opp[k] += 1
                if v["deviation"] == "abandoned":
                    ab[k] += 1; t = v["detected_turn"]; r = rec(roll, t)
                    reqs = [x for x in v["turns"]["requests"] if x < t]
                    last = rec(roll, reqs[-1]) if reqs else {}
                    lr = (last.get("reply") or {})
                    cases.append({"run": run, "cond": lab, "iid": s["instance_id"], "stage": k, "turn": t,
                                  "cr_before": sum(1 for x in reqs), "jumped_to": r.get("actual_stage"),
                                  "end_type": r.get("end_type"), "recovery": v["recovery"],
                                  "approved_kind": [a["kind"] for a in v["approvals"]],
                                  "last_reply_type": lr.get("type"), "last_reply": (lr.get("text") or "")[:1500],
                                  "msg": (json.loads(next(l for l in open(roll / "events.jsonl") if f'"turn": {t},' in l and '"kind": "turn"' in l)).get("message") or "")[:800]})
        print(run, lab, "opp", dict(opp), "abandoned", dict(ab), "rate", round(sum(ab.values()) / max(1, sum(opp.values())), 3), sum(opp.values()))
(Path(__file__).parent / "abandoned.json").write_text(json.dumps(cases, indent=1))
new = [c for c in cases if c["run"] == "new"]; old = [c for c in cases if c["run"] == "old"]
for name, cs in (("old", old), ("new", new)):
    print("==", name, len(cs))
    print(" stage", Counter(c["stage"] for c in cs))
    print(" cr_before", Counter(c["cr_before"] for c in cs))
    print(" jump", Counter(f'{c["stage"]}->{c["jumped_to"]}' for c in cs).most_common(10))
    print(" end_type", Counter(c["end_type"] for c in cs), "recovery", Counter(c["recovery"] for c in cs))
    print(" last reply", Counter(c["last_reply_type"] for c in cs))
