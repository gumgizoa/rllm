"""9B C1 (c1-qwen35-9b-1130) against C2, C6 and C6 before UAT of the previous (full-qwen35-9b-1126 + rerun) and
the current run (full-qwen35-9b-p1-1129): resolve, exact McNemar per pair, and for the tasks C1 solved but a
workflow condition did not, how that rollout ended; C1 cost (steps, peak prompt) against C2/C6."""
import json, math, statistics as st, sys
from collections import Counter
from pathlib import Path
sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(Path(__file__).parent))
from compare import rollouts, RUNSETS  # noqa: E402
RUNS = HERE / "out/runs"
RUNSETS["c1"] = ["c1-qwen35-9b-1130"]

def mcnemar(a, b):
    ids = a.keys() & b.keys(); x = sum(a[i] and not b[i] for i in ids); y = sum(b[i] and not a[i] for i in ids); n = x + y
    return x, y, (min(1, 2 * sum(math.comb(n, k) for k in range(min(x, y) + 1)) / 2**n) if n else 1.0)

def peak(roll):
    pts = [t for line in (roll / "events.jsonl").open() for e in [json.loads(line)] if e.get("kind") == "turn" for t in e.get("prompt_tokens") or []]
    steps = max((json.loads(l).get("steps") or 0 for l in (roll / "events.jsonl").open() if '"kind": "turn"' in l), default=0)
    return max(pts, default=0), steps

c1r = rollouts("c1", "c1")
C1 = {i: bool(v) for i, (_, _, v) in c1r.items()}
conds = {"C1": (C1, c1r)}
for run in ("old", "new"):
    for lab, name in (("c2-on", "C2"), ("c6-L2-on", "C6")):
        R = rollouts(run, lab)
        conds[f"{run} {name}"] = ({i: bool(v) for i, (_, _, v) in R.items()}, R)
        if name == "C6":
            conds[f"{run} C6@0"] = ({i: bool(s.get("uat_rounds")) and bool(s["uat_rounds"][0]["passed"]) for i, (_, s, _) in R.items()}, R)
print("== resolve")
for k, (v, _) in conds.items():
    print(f"  {k:9} {sum(v.values())}/{len(v)} = {sum(v.values())/len(v):.1%}")
print("== McNemar vs C1 (C1 only / other only / p)")
for k, (v, R) in conds.items():
    if k == "C1": continue
    x, y, p = mcnemar(C1, v)
    lost = [i for i in C1 if C1[i] and not v.get(i)]
    print(f"  C1 vs {k:9} {x:2} / {y:2}  p {p:.3f}  | C1-solved lost, how they ended: {dict(Counter(R[i][1]['termination'] for i in lost if i in R))}")
print("== cost (median steps, median peak prompt K)")
for k in ("C1", "new C2", "new C6"):
    _, R = conds[k]; xs = [peak(roll) for roll, _, _ in R.values()]
    print(f"  {k:7} steps {st.median(s for _, s in xs):.0f}  peak {st.median(p for p, _ in xs)/1000:.0f}K  terminations {dict(Counter(s['termination'] for _, s, _ in R.values()))}")
both = [i for i in C1 if C1[i] and conds['new C2'][0].get(i) and conds['new C6'][0].get(i)]
print(f"== solved by C1, new C2 and new C6: {len(both)}; by any of the three: {sum(1 for i in C1 if C1[i] or conds['new C2'][0].get(i) or conds['new C6'][0].get(i))}")
