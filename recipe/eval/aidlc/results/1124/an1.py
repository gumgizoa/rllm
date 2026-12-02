import json, math, statistics as st
from collections import Counter
from pathlib import Path
R = json.loads((Path(__file__).parent / "rows.json").read_text())
Ts = sorted(R["C1"], key=lambda t: int(t[1:]))
def mc(a, b):
    n01 = sum(1 for t in Ts if a[t] and not b[t]); n10 = sum(1 for t in Ts if b[t] and not a[t]); n = n01 + n10
    p = min(1, 2 * sum(math.comb(n, k) for k in range(min(n01, n10) + 1)) / 2**n) if n else 1
    return n01, n10, round(p, 4)
res = {c: {t: bool(R[c][t]["resolved"]) for t in Ts} for c in R}
BUD = {"step_limit", "context_exceeded"}
c6 = R["C6"]
# C6 before UAT: round0 verdict; never reached -> False
res["C6@0"] = {t: bool(c6[t].get("uat")) and c6[t]["uat"][0] for t in Ts}
res["C6uat"] = {t: c6[t]["term"] == "uat_passed" for t in Ts}
for c in ["C1", "C2", "C6", "C6@0", "C6uat", "C2old", "C6old"]: print(c, sum(res[c].values()))
for a, b in [("C1","C2"),("C1","C6"),("C1","C6@0"),("C2","C6"),("C2","C6@0"),("C6@0","C6"),("C2old","C2"),("C6old","C6")]:
    print(a, "vs", b, "(a only, b only, p)", mc(res[a], res[b]))
def term(c, t): return R[c][t].get("term")
print("\nC1 fail:", [(t, res["C2"][t], res["C6"][t]) for t in Ts if not res["C1"][t]])
for c in ["C2", "C6"]:
    lost = [t for t in Ts if res["C1"][t] and not res[c][t]]
    print(c, "lost vs C1:", [(t, term(c, t)) for t in lost])
    print(c, "all fails:", Counter(("budget" if term(c,t) in BUD else term(c,t)) for t in Ts if not res[c][t]))
# UAT vs official cross-tab
print("\nC6 term x official:", Counter((c6[t]["term"], res["C6"][t]) for t in Ts))
print("uat rounds dist:", Counter(tuple(c6[t].get("uat", [])) for t in Ts))
print("uat infra:", sum(any(c6[t].get("uat_infra") or []) for t in Ts))
print("C6@0 vs C6 off diag:", [(t, c6[t]["uat"], res["C6"][t]) for t in Ts if res["C6@0"][t] != res["C6"][t]])
print("uat pass but official fail:", [t for t in Ts if res["C6uat"][t] and not res["C6"][t]])
print("official pass not uat_passed:", [(t, c6[t]["term"], c6[t]["uat"]) for t in Ts if res["C6"][t] and not res["C6uat"][t]])
print("C2 official vs term:", Counter((R["C2"][t]["term"], res["C2"][t]) for t in Ts))
print("C1 term:", Counter(R["C1"][t].get("term") for t in Ts), "C1 steps med", st.median(R["C1"][t]["steps"] for t in Ts), "peak med", st.median(R["C1"][t]["peak_ctx"] for t in Ts))
