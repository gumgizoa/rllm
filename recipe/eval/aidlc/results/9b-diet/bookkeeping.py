"""How agents write aidlc-docs/audit.md and aidlc-state.md (model-visible cost per kind of access)."""
import json, gzip, glob, re, tarfile, statistics as st
from collections import Counter, defaultdict
RUNS = "../runs/"
def latest(run, label):
    out = {}
    for d in sorted(glob.glob(f"{RUNS}{run}/{label}/*/attempt*")): out[d.split("/")[-2]] = d
    return out
def kind(tool, a, f):
    c = a.get("command") or ""
    if tool == "file_editor":
        return {"view": "read", "create": "create (whole file)", "str_replace": "edit (str_replace)", "insert": "edit (insert)"}.get(c, c)
    if re.search(rf">>\s*\S*{re.escape(f)}", c): return "append (shell >>)"
    if re.search(rf"(?<!>)>\s*\S*{re.escape(f)}", c): return "overwrite (shell >)"
    if re.search(r"\b(python3?|sed -i|perl)\b", c): return "edit (script)"
    if re.search(r"\b(cat|tail|head|sed -n|grep|wc)\b", c): return "read"
    return "other"
for name, runs, label in (("3.8 C6", ["full-flash-next-1124"], "c6-L2-on"), ("3.8 C2", ["full-flash-next-1124", "full-flash-next-1124-rerun"], "c2-on")):
    roll = {}
    for r in runs: roll.update(latest(r, label))
    for f in ("audit.md", "aidlc-state.md"):
        cnt = defaultdict(list); cost = defaultdict(list); sizes = []; heads = Counter(); tot = []
        for d in roll.values():
            try: ev = [json.loads(l) for l in gzip.open(d + "/conversation.jsonl.gz", "rt")]
            except FileNotFoundError: continue
            obs = {e.get("action_id"): e for e in ev if e.get("kind") == "ObservationEvent"}
            c1 = Counter(); k1 = Counter()
            for e in ev:
                if e.get("kind") != "ActionEvent": continue
                a = e.get("action") or {}; tool = e.get("tool_name")
                txt = (a.get("path") or "") + " " + (a.get("command") or "")
                if "aidlc-docs/" + f not in txt and not (tool == "file_editor" and (a.get("path") or "").endswith("/" + f)): continue
                k = kind(tool, a, f); o = obs.get(e["id"])
                n = len(json.dumps(a, ensure_ascii=False)) + (len(json.dumps(o["observation"].get("content"), ensure_ascii=False)) if o else 0)
                c1[k] += 1; k1[k] += n / 3.6
            tot.append(sum(k1.values()))
            for k in ["read", "append (shell >>)", "edit (str_replace)", "edit (insert)", "create (whole file)", "edit (script)", "overwrite (shell >)", "other"]:
                cnt[k].append(c1[k]); cost[k].append(k1[k])
            try:
                with tarfile.open(d + "/aidlc-docs.tar.gz") as tf:
                    t = tf.extractfile("aidlc-docs/" + f).read().decode()
                sizes.append(len(t))
                for h in re.findall(r"^## (.+)$", t, re.M): heads[re.sub(r"\d.*|[-:(].*", "", h).strip()[:40]] += 1
            except Exception: pass
        print(f"== {name} {f}: final size median {st.median(sizes):.0f} chars (~{st.median(sizes)/3.6/1000:.1f}K tok), p90 {sorted(sizes)[int(.9*len(sizes))]:.0f}; model-visible cost per rollout median {st.median(tot)/1000:.1f}K tok")
        for k in sorted(cnt, key=lambda k: -sum(cost[k])):
            if sum(cnt[k]): print(f"   {k:22s} calls median {st.median(cnt[k]):4.0f} mean {st.mean(cnt[k]):5.1f} | tokens median {st.median(cost[k])/1000:5.1f}K mean {st.mean(cost[k])/1000:5.1f}K")
        if f == "audit.md": print("   entry headings (top):", heads.most_common(12))
        else: print("   section headings (top):", heads.most_common(10))
