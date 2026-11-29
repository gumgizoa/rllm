import json, statistics as st, math, random
from collections import Counter
from pathlib import Path
R = json.loads((Path(__file__).parent / "rows.json").read_text())
Ts = sorted(R["C1"], key=lambda t: int(t[1:]))
BUD = {"step_limit", "context_exceeded"}
c6 = R["C6"]; c2 = R["C2"]
rate = {t: c6[t]["rec"]["disclosed"] / c6[t]["rec"]["hidden"] for t in Ts if c6[t]["rec"]["hidden"]}
def hrate(t, kind):  # hidden+partial (true hidden)
    bk = c6[t]["rec"]["by_kind"]; h = sum(bk.get(k, [0,0])[0] for k in kind); d = sum(bk.get(k, [0,0])[1] for k in kind)
    return d / h if h else None
print("tasks with hidden atoms", len(rate), "mean rate", round(st.mean(rate.values()), 3), "full recovery", sum(v == 1 for v in rate.values()))
def mw(a, b):  # Mann-Whitney U two-sided via permutation
    obs = st.mean(a) - st.mean(b); pool = a + b; n = len(a); cnt = 0; N = 20000; rnd = random.Random(0)
    for _ in range(N):
        rnd.shuffle(pool)
        if abs(st.mean(pool[:n]) - st.mean(pool[n:])) >= abs(obs) - 1e-12: cnt += 1
    return round(obs, 3), cnt / N
def pb(xs, ys):
    mx, my = st.mean(xs), st.mean(ys); sx = math.sqrt(sum((x-mx)**2 for x in xs)); sy = math.sqrt(sum((y-my)**2 for y in ys))
    return sum((x-mx)*(y-my) for x, y in zip(xs, ys)) / (sx*sy)
for lab, sel, outc in [("C6 final", lambda t: True, lambda t: c6[t]["resolved"]),
                        ("C6 round0 among UAT-reached", lambda t: bool(c6[t]["uat"]), lambda t: c6[t]["uat"][0]),
                        ("C6 final among non-budget", lambda t: c6[t]["term"] not in BUD, lambda t: c6[t]["resolved"])]:
    for kname, f in [("all atoms", lambda t: rate[t]), ("hidden+partial", lambda t: hrate(t, ["hidden", "partial"])), ("derivable", lambda t: hrate(t, ["derivable"]))]:
        ts = [t for t in rate if sel(t) and f(t) is not None]
        y = [f(t) for t in ts if outc(t)]; n = [f(t) for t in ts if not outc(t)]
        if len(n) < 1: print(lab, kname, "no failures"); continue
        print(f"{lab:30} {kname:15} resolved n={len(y)} mean {st.mean(y):.3f} | unresolved n={len(n)} mean {st.mean(n):.3f} | diff,p={mw(y, n)} r_pb={pb([f(t) for t in ts], [1.0 if outc(t) else 0.0 for t in ts]):.3f}")
# buckets
print("\nbucket: recovery rate -> C6 resolve (final, round0)")
for lo, hi in [(0, .5), (.5, .8), (.8, .99), (.99, 1.01)]:
    ts = [t for t in rate if lo <= rate[t] < hi]
    print(f"[{lo},{hi}) n={len(ts)} final {sum(bool(c6[t]['resolved']) for t in ts)} round0-pass {sum(bool(c6[t]['uat']) and c6[t]['uat'][0] for t in ts)} budget {sum(c6[t]['term'] in BUD for t in ts)}")
# unrecovered true-hidden atoms in failed tasks
print("\nunresolved C6 tasks: recovery", [(t, c6[t]["rec"]["disclosed"], c6[t]["rec"]["hidden"], c6[t]["term"]) for t in Ts if not c6[t]["resolved"]])
print("UAT round0 failed tasks recovery:", [(t, c6[t]["rec"]["disclosed"], c6[t]["rec"]["hidden"], c6[t]["uat"], c6[t]["term"]) for t in Ts if c6[t]["uat"] and not c6[t]["uat"][0]])
# by stage & gate
agg = Counter(); agg2 = Counter()
for t in Ts:
    for s, (h, d) in c6[t]["rec"]["by_stage"].items(): agg[s, "h"] += h; agg[s, "d"] += d
    for g, n in c6[t]["rec"]["first_gate"].items(): agg2[g] += n
print({s: f"{agg[s,'d']}/{agg[s,'h']}" for s in ("requirements", "application_design", "functional_design")}, "first gate:", dict(agg2))
# questions C2 vs C6; response types
for c in ("C2", "C6"):
    q = [R[c][t]["questions"] for t in Ts]; rt = Counter()
    for t in Ts: rt.update(R[c][t]["resp"])
    print(c, "questions mean", round(st.mean(q), 1), "median", st.median(q), dict(rt))
# paired stage diffs C6-C2
STG = ["RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT", "post"]
print("\npaired C6-C2 per stage (mean diff): steps / ctxK / minutes / review_rounds / change_requests / question_rounds")
for s in STG:
    d = lambda k: st.mean(c6[t]["stages"].get(s, {}).get(k, 0) - c2[t]["stages"].get(s, {}).get(k, 0) for t in Ts)
    w = lambda k: st.mean(c6[t]["wf"].get(s, {}).get(k, 0) - c2[t]["wf"].get(s, {}).get(k, 0) for t in Ts) if s != "post" else 0
    print(f"{s:4} {d('steps'):+6.1f} {d('ctx_added')/1e3:+6.1f} {d('seconds')/60:+6.1f} {w('review_rounds'):+.2f} {w('change_requests'):+.2f} {w('question_rounds'):+.2f}")
for c in ("C2", "C6"):
    tot = Counter()
    for t in Ts:
        for s, v in R[c][t]["wf"].items(): tot[s, "cr"] += v["change_requests"]; tot[s, "qr"] += v["question_rounds"]; tot[s, "rr"] += v["review_rounds"]; tot[s, "auto"] += v["approval_kinds"].count("auto")
    print(c, "change requests by stage", {s: tot[s, "cr"] for s in STG[:-1]}, "question rounds", {s: tot[s, "qr"] for s in ("RA", "AD", "FD")}, "auto approvals", {s: tot[s,"auto"] for s in STG[:-1] if tot[s,"auto"]})
print("approval kinds:", Counter(k for t in Ts for v in c6[t]["wf"].values() for k in v["approval_kinds"]))
