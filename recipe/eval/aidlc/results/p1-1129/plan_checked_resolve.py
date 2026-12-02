"""plan_checked vs resolve (new run): resolve rate per checkbox class, point-biserial r of the item
(pass=1) and of the ticked share with resolve, permutation p; again without budget failures and within
rollouts whose CG was approved (the workflow reached the end of Code Generation)."""
import json, random, statistics as st, math
from pathlib import Path
P = json.loads((Path(__file__).parent / "plan_checked.json").read_text())
BUDGET = {"context_exceeded", "step_limit", "agent_timeout"}

def pb(xs, ys):
    if len(set(xs)) < 2 or len(set(ys)) < 2: return float("nan")
    mx, my = st.mean(xs), st.mean(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))

def perm(xs, ys, n=10000):
    r0 = pb(xs, ys); rnd = random.Random(0); ys = list(ys); h = 0
    for _ in range(n):
        rnd.shuffle(ys); h += abs(pb(xs, ys)) >= abs(r0) - 1e-12
    return round(r0, 3), round((h + 1) / (n + 1), 4)

for run in ("new", "old"):
    for lab in ("c2-on", "c6-L2-on"):
        rows = P[f"{run}/{lab}"]
        print("==", run, lab)
        for c in ("all", "some", "none", "no_step_items", "no_plan"):
            rs = [r for r in rows if r["cls"] == c]
            if rs: print(f"  {c:14} {sum(r['resolved'] for r in rs):3}/{len(rs):3} = {sum(r['resolved'] for r in rs)/len(rs):.0%}")
        for name, sub in (("all", rows), ("no_budget", [r for r in rows if r["term"] not in BUDGET]), ("cg_approved", [r for r in rows if r["cg_appr"]])):
            ok = [r for r in sub if r["cls"] == "all"]; ng = [r for r in sub if r["cls"] != "all"]
            xs = [int(r["cls"] == "all") for r in sub]; ys = [int(r["resolved"]) for r in sub]
            share = [r["done"] / r["steps"] if r["steps"] else 0 for r in sub]
            print(f"  [{name}] n={len(sub)} checked {sum(r['resolved'] for r in ok)}/{len(ok)} vs not {sum(r['resolved'] for r in ng)}/{len(ng)}"
                  f"  item r,p={perm(xs, ys)}  share r,p={perm(share, ys)}")
