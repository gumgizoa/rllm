import json, statistics as st
from collections import Counter, defaultdict
from pathlib import Path
R = json.loads((Path(__file__).parent / "rows.json").read_text())
Ts = sorted(R["C1"], key=lambda t: int(t[1:]))
STG = ["RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT", "post"]
BUD = {"step_limit", "context_exceeded"}
def table(c, sel, title):
    rows = [R[c][t] for t in Ts if sel(R[c][t])]
    print(f"\n## {c} {title} n={len(rows)}  steps med {st.median(r['steps'] for r in rows)}  peak med {st.median(r['peak_ctx'] for r in rows)/1e3:.0f}K")
    print("stage  steps(mean)  share  ctx_added K(mean) share  minutes(mean)  code_turns  prompt_sum M")
    tot = {k: sum(r['stages'].get(s, {}).get(k, 0) for r in rows for s in STG) for k in ("steps", "ctx_added", "seconds", "prompt_sum")}
    for s in STG:
        g = lambda k: sum(r["stages"].get(s, {}).get(k, 0) for r in rows) / len(rows)
        print(f"{s:5} {g('steps'):7.1f} {100*g('steps')*len(rows)/tot['steps']:6.1f}% {g('ctx_added')/1e3:8.1f} {100*g('ctx_added')*len(rows)/tot['ctx_added']:6.1f}% {g('seconds')/60:8.1f} {g('code_turns'):6.2f} {g('prompt_sum')/1e6:7.2f}")
for c in ["C2", "C6"]:
    table(c, lambda r: True, "all")
    table(c, lambda r: r["term"] not in BUD, "finished")
    table(c, lambda r: r["term"] in BUD, "budget-failed")
c1 = [R["C1"][t] for t in Ts]
print("\nC1 steps med", st.median(r["steps"] for r in c1), "mean", st.mean(r["steps"] for r in c1), "peak med", st.median(r["peak_ctx"] for r in c1))
# Where did budget failures end (stage of last turn) and ctx at entering CG
for c in ["C2", "C6"]:
    print(c, "budget fail last stage:", Counter([s for s in STG if s in R[c][t]["stages"]][-1] for t in Ts if R[c][t]["term"] in BUD))
# ctx at start of CG = sum ctx_added of stages before CG (approx); compare budget vs finished
for c in ["C2", "C6"]:
    for lab, sel in [("fin", lambda r: r["term"] not in BUD), ("bud", lambda r: r["term"] in BUD)]:
        pre = [sum(r["stages"].get(s, {}).get("ctx_added", 0) for s in STG[:6]) for r in R[c].values() if sel(r)]
        prest = [sum(r["stages"].get(s, {}).get("steps", 0) for s in STG[:6]) for r in R[c].values() if sel(r)]
        print(c, lab, "ctx before CG med %.0fK" % (st.median(pre)/1e3), "steps before CG med", st.median(prest))
