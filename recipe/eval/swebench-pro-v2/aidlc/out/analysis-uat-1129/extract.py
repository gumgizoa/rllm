"""Rows for uat-flash-next-1129 and the same tasks of diet-flash-next-1127. Writes rows.json."""
import json, sys, tarfile, re
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from common import condition_verdicts, read_jsonl, rollout_atoms_dir
from analyze import recovery
RUNS = HERE / "out/runs"
from rllm.data.dataset import DatasetRegistry
ds = DatasetRegistry.load_dataset("swebenchpro_v2_feat", "test")
idx = [int(x) for x in (HERE / "out/atoms-v3/c6-task-indices.txt").read_text().strip().split(",")]
label = {ds[i]["id"]: f"T{k+1}" for k, i in enumerate(idx)}

def docs(roll):
    p = roll / "aidlc-docs.tar.gz"; out = {}
    if not p.exists(): return out
    with tarfile.open(p) as t:
        for m in t.getmembers():
            if m.isfile(): out[m.name.removeprefix("aidlc-docs/")] = t.extractfile(m).read().decode("utf-8", "replace")
    return out

def rollout(roll):
    s = json.loads((roll / "summary.json").read_text())
    ev = read_jsonl(roll / "events.jsonl")
    turns = {e["turn"]: e for e in ev if e.get("kind") == "turn"}
    st = defaultdict(Counter); prev = 0; peak = 0; per_turn = []
    replies = Counter(); warn = Counter(); turn_items = defaultdict(Counter); reviews = Counter(); devs = []
    qfiles = Counter(); qrej = Counter()
    for t in sorted(turns):
        e = turns[t]; pt = e.get("prompt_tokens") or []
        try: rec = json.load(open(roll / f"records/turn-{t}.json"))
        except FileNotFoundError: rec = {}
        stg = rec.get("actual_stage") or rec.get("expected_stage") or "?"
        if stg == "done": stg = "post"
        last = pt[-1] if pt else prev
        c = st[stg]; c["turns"] += 1; c["steps"] += len(pt); c["add"] += max(0, last - prev); c["seconds"] += e.get("seconds") or 0
        code = [p for _, p in (e.get("changes") or []) if not p.startswith("aidlc-docs")]
        c["code_turns"] += bool(code)
        per_turn.append({"t": t, "stage": stg, "first": pt[0] if pt else prev, "last": last, "steps": len(pt), "code": bool(code)})
        prev = last; peak = max(peak, max(pt, default=0))
        rep = rec.get("reply") or {}
        replies[rep.get("type")] += 1
        if rep.get("warning") or (rep.get("text") or "").startswith("[WARNING]"):
            m = re.match(r"\[WARNING\]\s*([^.]{0,60})", rep.get("text") or ""); warn[m.group(1) if m else "warning"] += 1
        for k, v in (rec.get("compliance") or {}).items(): turn_items[k][v] += 1
        rv = rec.get("review") or {}
        if rv.get("decision"): reviews[(rv.get("stage"), rv.get("decision"), rv.get("kind"))] += 1
        devs += [{"turn": t, **d} for d in rec.get("deviations") or []]
        ob = rec.get("observation") or {}
        for q in ob.get("questions") or []:
            qfiles[q.get("path") if isinstance(q, dict) else str(q)] += 1
        if ob.get("question_rejected"): qrej[str(ob.get("question_rejected"))] += 1
    wf = s.get("workflow") or {}
    stages = {}
    for k, v in (wf.get("stages") or {}).items():
        stages[k] = {"dev": v["deviation"], "rec": v["recovery"], "progress": v["progress"], **v["counters"],
                     "approval_kinds": [a["kind"] for a in v["approvals"]],
                     "comp": {ck: (cv.get("at_end") or {}).get("value") for ck, cv in (v.get("compliance") or {}).items()},
                     "comp_gate_fail": {ck: sum(1 for g in cv.get("at_gate") or [] if g.get("value") not in ("pass", "n/a")) for ck, cv in (v.get("compliance") or {}).items()}}
    led = read_jsonl(roll / "ledger.jsonl") if (roll / "ledger.jsonl").exists() else []
    d = docs(roll)
    row = {"iid": s["instance_id"], "T": label.get(s["instance_id"]), "cond": s["condition"], "term": s["termination"],
           "agent_s": s.get("agent_seconds"), "turns": len(turns), "steps": sum(len(e.get("prompt_tokens") or []) for e in turns.values()),
           "peak": peak, "base": per_turn[0]["first"] if per_turn else 0, "stages_ctx": {k: dict(v) for k, v in st.items()},
           "per_turn": per_turn, "wf": stages, "end_reason": wf.get("end_reason"), "replies": replies, "warn": warn,
           "turn_items": {k: dict(v) for k, v in turn_items.items()}, "reviews": {"|".join(map(str, k)): v for k, v in reviews.items()},
           "devs": devs, "qfiles": qfiles, "qrej": qrej,
           "uat": [u["passed"] for u in s.get("uat_rounds") or []],
           "questions": sum(1 for r in led if r.get("disclosure_path") == "question"),
           "resp": Counter(r.get("response_type") for r in led),
           "doc_bytes": {k: len(v) for k, v in d.items()},
           "state": d.get("aidlc-state.md", ""), "audit_heads": re.findall(r"^## (.*)$", d.get("audit.md", ""), re.M),
           "audit_fields": Counter(re.findall(r"^\*\*([A-Za-z ]+)\*\*:", d.get("audit.md", ""), re.M)),
           "first_input_len": len((re.search(r"\*\*User Input\*\*:(.*?)(?=\n\*\*|\n## |\Z)", d.get("audit.md", ""), re.S) or [None, ""])[1]) if d.get("audit.md") else None,
           "sim_usage": s.get("simulator_usage")}
    if s["condition"] == "c6":
        r = recovery(s["instance_id"], led, rollout_atoms_dir(roll))
        row["rec"] = {"hidden": len(r["hidden"]), "disclosed": len(r["disclosed"]),
                      "by_kind": {k: [sum(1 for a in r["hidden"] if r["kind"][a] == k), sum(1 for a in r["disclosed"] if r["kind"][a] == k)] for k in set(r["kind"].values())},
                      "first_gate": Counter(v["gate"] for v in r["disclosed"].values())}
    return row

def cond(runs, lab):
    out = {}
    for run in runs:
        rd = RUNS / run; v = condition_verdicts(rd, lab)
        for summ in sorted((rd / lab).glob("*/*/summary.json")):
            iid = summ.parent.parent.name
            if iid not in sub: continue
            row = rollout(summ.parent); row["resolved"] = v.get(iid); out[iid] = row
    return {r["T"]: r for r in out.values()}


def uat_info(roll):
    out = []
    for f in sorted((roll / "records").glob("turn-*.json"), key=lambda p: int(p.stem.split("-")[1])):
        r = json.loads(f.read_text())
        if r.get("actual_stage") != "UAT": continue
        e = next((x for x in read_jsonl(roll / "events.jsonl") if x.get("kind") == "turn" and x["turn"] == r["turn"]), {})
        pt = e.get("prompt_tokens") or []
        out.append({"turn": r["turn"], "end_type": r.get("end_type"), **(r.get("uat") or {}), "comp": r.get("compliance"),
                    "reply": (r.get("reply") or {}).get("type"), "reply_head": ((r.get("reply") or {}).get("text") or "")[:120],
                    "end": r.get("end_reason"), "steps": len(pt), "first": pt[0] if pt else None, "last": pt[-1] if pt else None})
    return out

def cond(run, lab, keep=None):
    out = {}
    rd = RUNS / run; v = condition_verdicts(rd, lab)
    for summ in sorted((rd / lab).glob("*/*/summary.json")):
        iid = summ.parent.parent.name
        if keep is not None and iid not in keep: continue
        row = rollout(summ.parent); row["resolved"] = v.get(iid); row["uat_turns"] = uat_info(summ.parent)
        row["uat_detail"] = [{k: u.get(k) for k in ("label", "passed", "f2p_failed", "p2p_failed", "infra_error")} for u in json.loads((summ.parent / "summary.json").read_text()).get("uat_rounds") or []]
        d = docs(summ.parent); row["acc_files"] = sorted(k for k in d if k.startswith("construction/acceptance/"))
        out[iid] = row
    return {r["T"]: r for r in out.values()}

new = {"C2": cond("uat-flash-next-1129", "c2-on"), "C6": cond("uat-flash-next-1129", "c6-L2-on")}
keep = {c: {r["iid"] for r in v.values()} for c, v in new.items()}
old = {"C2": cond("diet-flash-next-1127", "c2-on", keep["C2"]), "C6": cond("diet-flash-next-1127", "c6-L2-on", keep["C6"])}
for o in old.values():
    for r in o.values(): r["uat_turns"] = []
rows = {"old": old, "new": new}
(Path(__file__).parent / "rows.json").write_text(json.dumps(rows, default=list))
print({r: {c: (len(d), sum(bool(x["resolved"]) for x in d.values())) for c, d in v.items()} for r, v in rows.items()})
