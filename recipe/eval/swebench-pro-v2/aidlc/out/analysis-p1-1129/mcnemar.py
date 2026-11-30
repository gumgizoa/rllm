"""Per-task flips and exact McNemar p of old vs new resolve (C2, C6, C6 before UAT)."""
import json, math, sys
from pathlib import Path
sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(Path(__file__).parent))
from compare import rollouts  # noqa: E402  (re-runs compare.py once)
def res(run, lab, at0=False):
    return {i: (bool(s.get("uat_rounds")) and bool(s["uat_rounds"][0]["passed"])) if at0 else bool(v) for i, (_, s, v) in rollouts(run, lab).items()}
for name, lab, at0 in (("C2", "c2-on", False), ("C6", "c6-L2-on", False), ("C6@0", "c6-L2-on", True)):
    a, b = res("old", lab, at0), res("new", lab, at0)
    ids = a.keys() & b.keys(); lost = sum(a[i] and not b[i] for i in ids); won = sum(b[i] and not a[i] for i in ids); n = lost + won
    p = min(1, 2 * sum(math.comb(n, k) for k in range(min(lost, won) + 1)) / 2**n) if n else 1
    print(name, len(ids), "old", sum(a[i] for i in ids), "new", sum(b[i] for i in ids), "won", won, "lost", lost, "p", round(p, 3))
