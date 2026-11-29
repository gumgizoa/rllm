"""What fills the context during Reverse Engineering (persistent part: tool calls and their outputs)."""
import json, gzip, glob, statistics as st
from collections import defaultdict, Counter
RUNS = "../runs/"
def latest(run, label):
    out = {}
    for d in sorted(glob.glob(f"{RUNS}{run}/{label}/*/attempt*")): out[d.split("/")[-2]] = d
    return out
def cat(e, obs):
    a = e.get("action") or {}; tool = e.get("tool_name"); c = (a.get("command") or "") if tool == "terminal" else ""
    path = a.get("path") or ""
    o = obs.get(e["id"]); olen = len(json.dumps((o["observation"].get("content") if o else ""), ensure_ascii=False)) if o else 0
    args = len(json.dumps(a, ensure_ascii=False))
    if "/opt/aidlc-swe" in c or "/opt/aidlc-swe" in path: return "rule_read", args + olen
    writes = tool == "file_editor" and a.get("command") in ("create", "str_replace", "insert")
    if writes and "aidlc-docs" in path: return "doc_write", args + olen
    if tool == "terminal" and "aidlc-docs" in c and ("<<" in c or ">" in c) and not c.strip().startswith(("cat aidlc", "ls")): return "doc_write", args + olen
    if "aidlc-docs" in c or "aidlc-docs" in path: return "doc_read", args + olen
    if tool == "terminal" and any(k in c for k in ("grep", "rg ", "find ", "ls", "tree")) and not any(k in c for k in ("cat ", "sed -n", "head", "tail")): return "repo_search", args + olen
    if tool in ("terminal", "file_editor"): return "repo_read", args + olen
    return "other_tool", args + olen
res = {}
for name, runs, label in (("3.8 C6", ["full-flash-next-1124"], "c6-L2-on"), ("3.8 C2", ["full-flash-next-1124", "full-flash-next-1124-rerun"], "c2-on")):
    roll = {}
    for r in runs: roll.update(latest(r, label))
    per = defaultdict(list); msgs = []
    for d in roll.values():
        try: ev = [json.loads(l) for l in gzip.open(d + "/conversation.jsonl.gz", "rt")]
        except FileNotFoundError: continue
        stage = {}
        for f in glob.glob(d + "/records/turn-*.json"):
            r = json.load(open(f)); stage[r["turn"]] = r.get("actual_stage") or r.get("expected_stage")
        obs = {e.get("action_id"): e for e in ev if e.get("kind") == "ObservationEvent"}
        turn = 0; acc = Counter()
        for e in ev:
            if e.get("kind") == "MessageEvent" and e.get("source") == "user": turn += 1; continue
            if stage.get(turn) not in ("RE", "WD") : continue
            if e.get("kind") == "ActionEvent":
                k, n = cat(e, obs); acc[k] += n
                acc["thought"] += len(json.dumps(e.get("thought") or "", ensure_ascii=False))
            elif e.get("kind") == "MessageEvent" and e.get("source") == "agent":
                acc["final_message"] += len(json.dumps(e.get("llm_message") or {}, ensure_ascii=False))
        for k in ("rule_read", "repo_search", "repo_read", "doc_read", "doc_write", "thought", "final_message", "other_tool"):
            per[k].append(acc[k] / 3.6)
    tot = [sum(v[i] for v in per.values()) for i in range(len(per["rule_read"]))]
    print(f"== {name}: RE+WD persistent context ~ median {st.median(tot)/1000:.0f}K tokens (n={len(tot)})")
    for k, v in per.items():
        print(f"   {k:14s} median {st.median(v)/1000:5.1f}K  mean {st.mean(v)/1000:5.1f}K  share {100*sum(v)/sum(tot):4.0f}%")
