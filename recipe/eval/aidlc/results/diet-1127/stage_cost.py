"""What fills the context in RE and CG(+UAT rework) for diet-flash-next-1127: tool-call categories, re-reads, big outputs."""
import json, gzip, glob, re, statistics as st, sys
from collections import defaultdict, Counter
RUN = sys.argv[1] if len(sys.argv) > 1 else "../runs/diet-flash-next-1127"
TEST = re.compile(r"\b(pytest|go test|npm (run )?test|jest|vitest|mocha|yarn test|npx (jest|vitest|mocha)|tox|unittest|cargo test|make test|ansible-test)\b")
BUILD = re.compile(r"\b(go build|go vet|tsc|npm (ci|install)|pip install|yarn (install|build)|make\b|eslint|gofmt|black|flake8|mypy)")
def text(o):
    c = (o or {}).get("observation", {}).get("content")
    if isinstance(c, list): return "".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c or ""
def cat(e):
    a = e.get("action") or {}; tool = e.get("tool_name"); c = (a.get("command") or "") if tool == "terminal" else ""
    path = a.get("path") or ""; fe = a.get("command") if tool == "file_editor" else None
    if "/opt/aidlc-swe" in c + path: return "rule_read", None
    if "aidlc-docs" in c + path:
        if fe in ("create", "str_replace", "insert") or ("<<" in c or re.search(r"[^2]>\s*aidlc", c)): return "doc_write", None
        return "doc_read", None
    if fe in ("create", "str_replace", "insert"): return "code_write", None
    if fe == "view": return "repo_read", path
    if TEST.search(c): return "test_run", None
    if BUILD.search(c): return "build_lint", None
    if re.search(r"\bgit (diff|show|log|status)", c): return "git", None
    m = re.match(r"\s*(?:cd \S+ && )?(cat|sed -n|head|tail|nl)\b.*?(\S+\.\w+)", c)
    if m: return "repo_read", m.group(2)
    if re.search(r"\b(grep|rg|find|ls|tree|wc)\b", c): return "repo_search", None
    return "other_cmd", None
def run(label):
    rows = []
    for d in sorted(glob.glob(f"{RUN}/{label}/*/attempt*")):
        try: ev = [json.loads(l) for l in gzip.open(d + "/conversation.jsonl.gz", "rt")]
        except FileNotFoundError: continue
        stage = {}
        for f in glob.glob(d + "/records/turn-*.json"):
            r = json.load(open(f)); stage[r["turn"]] = r.get("actual_stage") or r.get("expected_stage")
        obs = {e.get("tool_call_id"): e for e in ev if e.get("kind") == "ObservationEvent" or e.get("source") == "environment"}
        turn = 0; acc = defaultdict(Counter); reads = defaultdict(Counter); big = Counter(); calls = Counter(); uat = False
        for e in ev:
            if e.get("source") == "user" and e.get("kind", "MessageEvent") == "MessageEvent" and "llm_message" in e:
                turn += 1
                t = json.dumps(e.get("llm_message"))
                if "acceptance" in t.lower() and stage.get(turn) == "CG" and turn > 3: uat = True
                continue
            s = stage.get(turn)
            if s not in ("RE", "CG"): continue
            key = "CG-uat" if (s == "CG" and uat) else s
            if e.get("source") == "agent" and e.get("tool_name"):
                k, p = cat(e); o = text(obs.get(e.get("tool_call_id")))
                n = (len(json.dumps(e.get("action") or {}, ensure_ascii=False)) + len(o)) / 3.6
                acc[key][k] += n; calls[(key, k)] += 1
                acc[key]["thought"] += len(json.dumps(e.get("thought") or "", ensure_ascii=False)) / 3.6
                if p: reads[key][p] += 1
                if len(o) > 20000: big[(key, k)] += 1
        rows.append((acc, reads, big, calls))
    return rows
K = lambda x: f"{x/1000:.1f}K"
for label in ("c2-on", "c6-L2-on"):
    rows = run(label)
    for key in ("RE", "CG", "CG-uat"):
        per = defaultdict(list); n = 0
        for acc, reads, big, calls in rows:
            if key not in acc: continue
            n += 1
            for k in ("rule_read","repo_search","repo_read","doc_read","doc_write","code_write","test_run","build_lint","git","other_cmd","thought"):
                per[k].append(acc[key][k])
        if not n: continue
        tot = [sum(v[i] for v in per.values()) for i in range(n)]
        print(f"== {label} {key} n={n} persistent ~ med {K(st.median(tot))} p90 {K(sorted(tot)[int(.9*n)])}")
        for k, v in per.items():
            if sum(v): print(f"   {k:12s} med {K(st.median(v)):>6} mean {K(st.mean(v)):>6} share {100*sum(v)/sum(tot):3.0f}%")
        rr = [sum(c - 1 for c in reads[key].values() if c > 1) for _, reads, _, _ in rows if key in reads]
        allr = [sum(reads[key].values()) for _, reads, _, _ in rows if key in reads]
        bg = Counter()
        for _, _, big, _ in rows:
            for (kk, cat_), c in big.items():
                if kk == key: bg[cat_] += c
        cl = Counter()
        for *_, calls in rows:
            for (kk, cat_), c in calls.items():
                if kk == key: cl[cat_] += c
        print(f"   file reads med {st.median(allr) if allr else 0}, re-reads of same file med {st.median(rr) if rr else 0} | outputs >20K chars: {dict(bg)} | calls/rollout: " + " ".join(f"{k}:{v/n:.1f}" for k, v in cl.most_common()))
