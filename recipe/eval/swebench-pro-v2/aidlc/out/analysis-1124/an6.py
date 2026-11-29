import json, glob, sys
from collections import Counter
sys.path.insert(0, ".")
from pathlib import Path
from common import read_jsonl, rollout_atoms_dir
from analyze import recovery
cross = Counter(); q_by_gate = Counter(); disc_by_gate = Counter()
for summ in glob.glob("out/runs/full-flash-next-1124/c6-L2-on/*/*/summary.json"):
    roll = Path(summ).parent; s = json.load(open(summ)); led = read_jsonl(roll / "ledger.jsonl")
    r = recovery(s["instance_id"], led, rollout_atoms_dir(roll))
    for a, st_ in r["hidden"].items():
        cross[st_, r["disclosed"].get(a, {}).get("gate", "none")] += 1
    for row in led:
        if row.get("disclosure_path") == "question":
            q_by_gate[row["gate"]] += 1
            if row.get("hidden_atom_ids"): disc_by_gate[row["gate"]] += 1
for st_ in ("requirements", "application_design", "functional_design"):
    print(st_, {g: n for (s2, g), n in sorted(cross.items()) if s2 == st_})
print("questions per gate", dict(q_by_gate), "questions disclosing new/any hidden", dict(disc_by_gate))
R = json.loads(Path("out/analysis-1124/rows.json").read_text())
BUD = {"step_limit", "context_exceeded"}
# counterfactual: context cleanup after RE (keep ~8K of artifact) and AD+FD merge (save AD question round steps ~ half)
for key in ("C2", "C6"):
    bud = [r for r in R[key].values() if r["term"] in BUD]
    for name, ctx_save, step_save in [("drop RE exploration from context", lambda r: max(0, r["stages"].get("RE", {}).get("ctx_added", 0) - 8000), lambda r: 0),
                                       ("merge AD into FD (save AD steps/ctx)", lambda r: r["stages"].get("AD", {}).get("ctx_added", 0) * 0.5, lambda r: r["stages"].get("AD", {}).get("steps", 0) * 0.5),
                                       ("both", lambda r: max(0, r["stages"].get("RE", {}).get("ctx_added", 0) - 8000) + r["stages"].get("AD", {}).get("ctx_added", 0) * 0.5, lambda r: r["stages"].get("AD", {}).get("steps", 0) * 0.5)]:
        ok = [r["T"] for r in bud if (r["term"] == "context_exceeded" and r["peak_ctx"] - ctx_save(r) < 240000) or (r["term"] == "step_limit" and r["steps"] - step_save(r) < 240 )]
        print(key, name, f"{len(ok)}/{len(bud)} would have headroom", ok)
    print(key, "RE ctx share of peak (median):", sorted(round(r["stages"].get("RE", {}).get("ctx_added", 0) / r["peak_ctx"], 2) for r in R[key].values() if r["peak_ctx"])[len(R[key]) // 2])
