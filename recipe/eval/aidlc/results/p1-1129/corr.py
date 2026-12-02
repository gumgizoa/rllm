"""Compliance vs resolve per rollout, C2 and C6 separately, for each run.

Per rollout: the area scores and total of areas.py and a few raw workflow measures. For each measure:
mean among resolved vs unresolved, point-biserial r (Pearson with the 0/1 resolve) and a two-sided
permutation p (10000 shuffles of the resolve labels). Then the same within the rollouts that did not end
in a budget failure (context_exceeded, step_limit, agent_timeout), since a budget failure both cuts the
workflow short (lower compliance) and leaves the patch unfinished (unresolved).
C6 is resolve after UAT; C6@0 (first finish) is also reported.
"""
import json, math, random, statistics as st, sys
from pathlib import Path
sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(HERE / "out/analysis-uat-1129"))
from compare import rollouts, turn1_code, STAGES, FALLBACKS  # noqa: E402
from areas import score  # noqa: E402
BUDGET = {"context_exceeded", "step_limit", "agent_timeout"}
MEASURES = ("total", "flow", "interaction", "artifacts", "records", "code", "deviated_stages", "fallbacks", "turn1_code")

def rows(run, lab):
    out = []
    for iid, (roll, s, v) in rollouts(run, lab).items():
        sc = score(roll); stg = {k: x for k, x in s["workflow"]["stages"].items() if k in STAGES}
        fb = 0
        for p in (roll / "records").glob("turn-*.json"):
            r = json.loads(p.read_text()); rp = r.get("reply")
            fb += (rp.get("type") if isinstance(rp, dict) else rp) in FALLBACKS
        row = {"iid": iid, "resolved": bool(v), "term": s["termination"], "total": sc["total"], **sc["area"],
               "deviated_stages": sum(x["deviation"] != "none" for x in stg.values()), "fallbacks": fb, "turn1_code": int(turn1_code(roll))}
        if lab.startswith("c6"):
            row["resolved0"] = bool(s.get("uat_rounds")) and bool(s["uat_rounds"][0]["passed"])
        out.append(row)
    return out

def pb(xs, ys):
    if len(set(xs)) < 2 or len(set(ys)) < 2: return float("nan")
    mx, my = st.mean(xs), st.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return num / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))

def perm_p(xs, ys, n=10000, seed=0):
    r0 = pb(xs, ys)
    if r0 != r0: return float("nan")
    rnd = random.Random(seed); ys = list(ys); hit = 0
    for _ in range(n):
        rnd.shuffle(ys); hit += abs(pb(xs, ys)) >= abs(r0) - 1e-12
    return (hit + 1) / (n + 1)

def table(R, key):
    out = {}
    for m in MEASURES:
        xs = [r[m] for r in R if r.get(m) is not None]; ys = [int(r[key]) for r in R if r.get(m) is not None]
        a = [x for x, y in zip(xs, ys) if y]; b = [x for x, y in zip(xs, ys) if not y]
        out[m] = {"res": round(st.mean(a), 3) if a else None, "unres": round(st.mean(b), 3) if b else None,
                  "r": round(pb(xs, ys), 3), "p": round(perm_p(xs, ys), 4)}
    return out

if __name__ == "__main__":
    res = {}
    for run in ("old", "new"):
        for lab, keys in (("c2-on", ["resolved"]), ("c6-L2-on", ["resolved", "resolved0"])):
            R = rows(run, lab); nb = [r for r in R if r["term"] not in BUDGET]
            for key in keys:
                res[f"{run}/{lab}/{key}/all"] = {"n": len(R), "pos": sum(r[key] for r in R), "t": table(R, key)}
                res[f"{run}/{lab}/{key}/no_budget"] = {"n": len(nb), "pos": sum(r[key] for r in nb), "t": table(nb, key)}
            res[f"{run}/{lab}/rows"] = R
    (Path(__file__).parent / "corr.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        if k.endswith("rows"): continue
        print("==", k, "n", v["n"], "resolved", v["pos"])
        for m, x in v["t"].items():
            print(f"  {m:16} res {x['res']}  unres {x['unres']}  r {x['r']:+.3f}  p {x['p']}")
