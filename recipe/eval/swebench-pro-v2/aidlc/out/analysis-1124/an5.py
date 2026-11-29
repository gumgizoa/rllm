import json, glob, sys, statistics as st
from collections import Counter
sys.path.insert(0, ".")
from pathlib import Path
R = json.loads(Path("out/analysis-1124/rows.json").read_text())
lab_of = {}
# map iid->T via rows? rows keyed by T; rebuild from summaries using extract's label (re-derive via task indices order)
import os
idx = [int(x) for x in Path("out/atoms-v3/c6-task-indices.txt").read_text().strip().split(",")]
os.environ.setdefault("RLLM_HOME", "/data/MMI/eungizoa/rllm-home")
from rllm.data.dataset import DatasetRegistry
ds = DatasetRegistry.load_dataset("swebenchpro_v2_feat", "test"); T = {ds[i]["id"]: f"T{k+1}" for k, i in enumerate(idx)}
BUD = {"step_limit", "context_exceeded"}
def stage(rec):
    a = rec.get("actual"); a = a[0] if isinstance(a, list) and a else a
    return a or rec.get("expected")
for lab, key in (("c2-on", "C2"), ("c6-L2-on", "C6")):
    seq_bud = []; bt_fix = Counter()
    for summ in glob.glob(f"out/runs/full-flash-next-1124/{lab}/*/*/summary.json"):
        s = json.load(open(summ)); roll = Path(summ).parent; t = T[s["instance_id"]]
        if key == "C2" and t == "T4": continue
        ev = [json.loads(l) for l in open(roll / "events.jsonl")]
        recs = {e["turn"]: e for e in ev if e.get("kind") == "record"}
        turns = [e for e in ev if e.get("kind") == "turn"]
        seq = []
        uat_i = 0
        for e in turns:
            stg = stage(recs.get(e["turn"], {})) or "?"
            seq.append((stg, len(e.get("prompt_tokens") or []), (e.get("prompt_tokens") or [0])[-1] // 1000))
        bt_code = any(stage(recs.get(e["turn"], {})) == "BT" and any(not p.startswith("aidlc-docs") for _, p in e.get("changes") or []) for e in turns)
        bt_fix[bt_code, R[key][t]["resolved"]] += 1
        if s["termination"] in BUD:
            seq_bud.append((t, s["termination"], [x for x in seq if x[0] not in ("done",)][-4:], s.get("uat_rounds") and [u["passed"] for u in s["uat_rounds"]]))
    print(f"\n{key} BT changed code x resolved:", dict(bt_fix))
    for x in sorted(seq_bud, key=lambda x: int(x[0][1:])): print(" ", x)
