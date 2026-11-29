"""Context budget model for the workflow diet: what a compliant trajectory costs, per stage and per repeat."""
import json, glob, statistics as st
from collections import defaultdict
RUNS = "../runs/"
S = ["RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT"]
def latest(run, label):
    out = {}
    for d in sorted(glob.glob(f"{RUNS}{run}/{label}/*/attempt*")):
        out[d.split("/")[-2]] = d
    return out
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else 0
def per_turn(d):
    ev = [json.loads(l) for l in open(d + "/events.jsonl")]
    T = {e["turn"]: e for e in ev if e.get("kind") == "turn"}
    out = []; prev = 0
    for t in sorted(T):
        pt = T[t].get("prompt_tokens") or []
        first = pt[0] if pt else prev; last = pt[-1] if pt else prev
        try: rec = json.load(open(f"{d}/records/turn-{t}.json"))
        except FileNotFoundError: rec = {}
        out.append({"t": t, "first": first, "last": last, "add": max(0, last - prev), "stage": rec.get("actual_stage") or rec.get("expected_stage"),
                    "reply": (rec.get("reply") or {}).get("type"), "decision": (rec.get("review") or {}).get("decision"),
                    "code": any(not p.startswith("aidlc-docs") for _, p in (T[t].get("changes") or [])), "steps": len(pt)})
        prev = last
    s = json.load(open(d + "/summary.json"))
    return out, s
def load(runs, label):
    roll = {}
    for r in runs: roll.update(latest(r, label))
    return [per_turn(d) for d in roll.values()]
data = {
    "3.8 C2": load(["full-flash-next-1124", "full-flash-next-1124-rerun"], "c2-on"),
    "3.8 C6": load(["full-flash-next-1124"], "c6-L2-on"),
    "9B C2": load(["full-qwen35-9b-1126", "full-qwen35-9b-1126-rerun"], "c2-on"),
    "9B C6": load(["full-qwen35-9b-1126", "full-qwen35-9b-1126-rerun"], "c6-L2-on"),
}
res = {}
for name, rolls in data.items():
    base, pre_cg, codetest, peak, stage_add = [], [], [], [], defaultdict(list)
    rev_extra, uat_round, t1_solve = defaultdict(list), [], []
    for turns, s in rolls:
        if not turns: continue
        base.append(turns[0]["first"])
        peak.append(max(t["last"] for t in turns))
        cg_i = next((i for i, t in enumerate(turns) if t["stage"] == "CG"), None)
        if cg_i is not None:
            pre_cg.append(turns[cg_i - 1]["last"] if cg_i > 0 else turns[0]["first"])
            codetest.append(sum(t["add"] for t in turns[cg_i:]))
        acc = defaultdict(int)
        for t in turns: acc[t["stage"]] += t["add"]
        for st_ in S: stage_add[st_].append(acc.get(st_, 0))
        # cost of one extra review round: the turn after a request for changes, same stage
        for a, b in zip(turns, turns[1:]):
            if a["reply"] == "review" and a["decision"] == "request_changes":
                rev_extra[a["stage"]].append(b["add"])
        # cost of one UAT round: turns after uat feedback up to the next finish
        cur = None
        for t in turns:
            if cur is not None: cur += t["add"]
            if t["reply"] in ("uat_feedback", "end") and cur is not None:
                uat_round.append(cur); cur = None
            if t["reply"] == "uat_feedback":
                cur = 0
        t1_solve.append(turns[0]["last"] - turns[0]["first"])
    res[name] = dict(base=base, pre_cg=pre_cg, codetest=codetest, peak=peak, stage_add=stage_add, rev_extra=rev_extra, uat_round=uat_round, t1=t1_solve)
K = lambda x: f"{x/1000:.0f}K"
for name, r in res.items():
    print(f"== {name}: base med {K(st.median(r['base']))} | ctx before CG med {K(st.median(r['pre_cg']))} p90 {K(q(r['pre_cg'],.9))} | CG→end added med {K(st.median(r['codetest']))} p90 {K(q(r['codetest'],.9))} | peak med {K(st.median(r['peak']))} p90 {K(q(r['peak'],.9))}")
    print("   stage added med/p90:", " ".join(f"{s_}:{K(st.median(r['stage_add'][s_]))}/{K(q(r['stage_add'][s_],.9))}" for s_ in S))
    print("   extra review round (turn after request changes) med:", " ".join(f"{s_}:{K(st.median(v))}(n{len(v)})" for s_, v in sorted(r['rev_extra'].items(), key=lambda kv: S.index(kv[0]) if kv[0] in S else 99) if v))
    if r["uat_round"]: print(f"   UAT round med {K(st.median(r['uat_round']))} p90 {K(q(r['uat_round'],.9))} n{len(r['uat_round'])}")
    if name.startswith("9B"): print(f"   9B turn-1 solve (added in turn 1) med {K(st.median(r['t1']))} p90 {K(q(r['t1'],.9))}")
json.dump({k: {kk: (vv if not isinstance(vv, defaultdict) else dict(vv)) for kk, vv in v.items()} for k, v in res.items()}, open("budget.json", "w"))
