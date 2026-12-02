"""Information recovery vs resolve (C6 only: C2 has no hidden atoms). Per rollout: share of hidden atoms
that reached the agent (analyze.recovery), all paths and without the UAT path; by atom kind (atoms-v3:
hidden, partial, derivable). Point-biserial r with resolve (final and before UAT), permutation p; again
without budget failures."""
import json, sys
from collections import Counter
from pathlib import Path
sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(Path(__file__).parent))
from compare import rollouts  # noqa: E402
from corr import pb, perm_p, BUDGET  # noqa: E402
from analyze import recovery  # noqa: E402
from common import read_jsonl, rollout_atoms_dir  # noqa: E402

out = {}
for run in ("old", "new"):
    rows = []; paths = Counter()
    for iid, (roll, s, v) in rollouts(run, "c6-L2-on").items():
        r = recovery(iid, read_jsonl(roll / "ledger.jsonl"), rollout_atoms_dir(roll))
        n = len(r["hidden"]); d = r["disclosed"]
        pre = {a for a, x in d.items() if x["path"] != "uat"}
        paths.update(x["path"] for x in d.values())
        row = {"iid": iid, "n_atoms": n, "rec": len(d) / n if n else None, "rec_pre_uat": len(pre) / n if n else None,
               "resolved": bool(v), "resolved0": bool(s.get("uat_rounds")) and bool(s["uat_rounds"][0]["passed"]), "term": s["termination"]}
        for k in ("hidden", "partial", "derivable"):
            ids = [a for a, kd in r["kind"].items() if kd == k]
            row[f"rec_{k}"] = sum(a in d for a in ids) / len(ids) if ids else None
        rows.append(row)
    out[run] = rows
    print(f"== {run} C6: rollouts {len(rows)}, mean recovery {sum(r['rec'] for r in rows if r['rec'] is not None)/len(rows):.3f}, pre-UAT {sum(r['rec_pre_uat'] for r in rows if r['rec_pre_uat'] is not None)/len(rows):.3f}, paths {dict(paths)}")
    for sub, rs in (("all", rows), ("no_budget", [r for r in rows if r["term"] not in BUDGET])):
        for key, m in (("resolved", "rec"), ("resolved0", "rec_pre_uat"), ("resolved", "rec_hidden"), ("resolved", "rec_partial"), ("resolved", "rec_derivable")):
            xs = [r[m] for r in rs if r[m] is not None]; ys = [int(r[key]) for r in rs if r[m] is not None]
            a = [x for x, y in zip(xs, ys) if y]; b = [x for x, y in zip(xs, ys) if not y]
            print(f"  [{sub}] {m:14} vs {key:9} n={len(xs):3} resolved {sum(a)/len(a):.3f} unresolved {sum(b)/len(b):.3f} r {pb(xs, ys):+.3f} p {perm_p(xs, ys):.4f}")
(Path(__file__).parent / "recovery_corr.json").write_text(json.dumps(out, indent=1))
