"""Per-rollout table for run full-flash-next-1124 (+ C2 T4 rerun, C1 baseline). Writes rows.json."""
import json, sys, gzip
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from common import condition_verdicts, read_jsonl, rollout_atoms_dir
from analyze import recovery
RUNS = HERE / "out/runs"
idx = [int(x) for x in (HERE / "out/atoms-v3/c6-task-indices.txt").read_text().strip().split(",")]
from rllm.data.dataset import DatasetRegistry
ds = DatasetRegistry.load_dataset("swebenchpro_v2_feat", "test")
label = {ds[i]["id"]: f"T{k+1}" for k, i in enumerate(idx)}

def stage_of(rec):
    a = rec.get("actual")
    if isinstance(a, list): a = a[0] if a else None
    return a or rec.get("expected")

def rollout(roll: Path, resolved):
    s = json.loads((roll / "summary.json").read_text())
    ev = read_jsonl(roll / "events.jsonl")
    turns = {e["turn"]: e for e in ev if e.get("kind") == "turn"}
    recs = {e["turn"]: e for e in ev if e.get("kind") == "record"}
    st = defaultdict(lambda: Counter())
    prev_last = 0; peak = 0; tot_prompt = 0
    for t in sorted(turns):
        e = turns[t]; pt = e.get("prompt_tokens") or []
        stg = stage_of(recs.get(t, {})) or ("C1" if s["condition"] == "c1" else "?")
        if stg == "done": stg = "post"
        last = pt[-1] if pt else prev_last
        c = st[stg]
        c["turns"] += 1; c["steps"] += len(pt) if pt else 0; c["seconds"] += e.get("seconds") or 0
        c["ctx_added"] += max(0, last - prev_last); c["prompt_sum"] += sum(pt)
        code = [p for _, p in (e.get("changes") or []) if not p.startswith("aidlc-docs")]
        c["code_files"] += len(code); c["code_turns"] += bool(code)
        prev_last = last; peak = max(peak, max(pt, default=0)); tot_prompt += sum(pt)
    row = {"T": label.get(s["instance_id"]), "cond": s["condition"], "resolved": resolved,
           "term": s["termination"], "agent_s": s.get("agent_seconds"), "turns": len(turns),
           "steps": max((e.get("steps") or 0 for e in turns.values()), default=0),
           "peak_ctx": peak, "prompt_sum": tot_prompt, "stages": {k: dict(v) for k, v in st.items()}}
    wf = s.get("workflow")
    if wf:
        row["wf"] = {k: {"dev": v["deviation"], "rec": v["recovery"], "progress": v["progress"], **v["counters"],
                         "approval_kinds": [a["kind"] for a in v["approvals"]]} for k, v in wf["stages"].items()}
        row["replies"] = Counter(e.get("reply") for e in recs.values())
        row["uat"] = [u["passed"] for u in s.get("uat_rounds") or []]
        row["uat_infra"] = [u.get("infra_error") for u in s.get("uat_rounds") or []]
    led = read_jsonl(roll / "ledger.jsonl") if (roll / "ledger.jsonl").exists() else []
    row["questions"] = sum(1 for r in led if r.get("disclosure_path") == "question")
    row["resp"] = Counter(r.get("response_type") for r in led)
    if s["condition"] == "c6":
        r = recovery(s["instance_id"], led, rollout_atoms_dir(roll))
        row["rec"] = {"hidden": len(r["hidden"]), "disclosed": len(r["disclosed"]),
                      "by_kind": {k: [sum(1 for a in r["hidden"] if r["kind"][a] == k), sum(1 for a in r["disclosed"] if r["kind"][a] == k)] for k in set(r["kind"].values())},
                      "by_stage": {k: [sum(1 for a in r["hidden"] if r["hidden"][a] == k), sum(1 for a in r["disclosed"] if r["hidden"][a] == k)] for k in set(r["hidden"].values())},
                      "first_gate": Counter(v["gate"] for v in r["disclosed"].values())}
    return s["instance_id"], row

def cond(run_dir: Path, lab: str):
    v = condition_verdicts(run_dir, lab); out = {}
    for summ in sorted((run_dir / lab).glob("*/*/summary.json")):
        iid, row = rollout(summ.parent, None)
        row["resolved"] = v.get(iid); out[iid] = row
    return out

rows = {}
c2 = cond(RUNS / "full-flash-next-1124", "c2-on")
c2.update(cond(RUNS / "full-flash-next-1124-rerun", "c2-on"))
rows["C2"] = c2
rows["C6"] = cond(RUNS / "full-flash-next-1124", "c6-L2-on")
A = HERE / "out/archive/workflow-2026-11-17/runs/final"
for lab, name in [("c1", "C1"), ("c2", "C2old"), ("c6-L2", "C6old")]:
    v = condition_verdicts(A, lab)
    rows[name] = {i: {"resolved": v.get(i), "T": label.get(i)} for i in label}
    if lab == "c1":
        for summ in sorted((A / lab).glob("*/*/summary.json")):
            iid, row = rollout(summ.parent, v.get(json.loads(summ.read_text())["instance_id"]))
            if iid in label: rows[name][iid] = row
# key by T label only
out = {c: {r["T"]: r for r in d.values() if r.get("T")} for c, d in rows.items()}
(Path(__file__).parent / "rows.json").write_text(json.dumps(out))
print({c: (len(d), sum(bool(r["resolved"]) for r in d.values())) for c, d in out.items()})
