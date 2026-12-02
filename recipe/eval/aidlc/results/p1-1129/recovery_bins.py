"""Resolve by bins of the per-rollout recovery rate (C6), all rollouts and without context_exceeded
(and without any budget failure), from recovery_corr.json: all atoms and per atoms-v3 kind (hidden,
partial, derivable; a rollout counts in a kind only when its task has atoms of that kind)."""
import json
from pathlib import Path
d = json.loads((Path(__file__).parent / "recovery_corr.json").read_text())
BINS = (("< 0.5", lambda x: x < 0.5), ("0.5 - 0.75", lambda x: 0.5 <= x < 0.75), ("0.75 - 1", lambda x: 0.75 <= x < 1), ("1.0", lambda x: x == 1))
for run in ("old", "new"):
    for key in ("rec", "rec_hidden", "rec_partial", "rec_derivable"):
        rows = [r for r in d[run] if r[key] is not None]
        print(f"== {run} C6, {key} (n={len(rows)})")
        for name, f in BINS:
            b = [r for r in rows if f(r[key])]
            nc = [r for r in b if r["term"] != "context_exceeded"]
            nb = [r for r in b if r["term"] not in ("context_exceeded", "step_limit", "agent_timeout")]
            fr = lambda xs: f"{sum(r['resolved'] for r in xs)}/{len(xs)}"
            print(f"  {name:11} all {fr(b):7} no ctx {fr(nc):7} no budget {fr(nb):7}  terms {dict(__import__('collections').Counter(r['term'] for r in b if not r['resolved']))}")
