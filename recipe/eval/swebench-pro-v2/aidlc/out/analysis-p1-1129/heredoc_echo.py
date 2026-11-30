"""Heredoc echo in the terminal tool: a command with a heredoc (`cat > f << 'X'`, `python3 << 'X'`) gets its
whole body echoed back in the observation, each line wrapped in bracketed-paste escape codes
(ESC[?2004l ESC[?2004h), cut at 30000 chars. Per rollout: heredoc commands, their argument chars and the
chars of their echoed outputs, escape-code chars, share of all tool chars; overflow vs completed."""
import gzip, json, statistics as st
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]; RUN = HERE / "out/runs/full-qwen35-9b-p1-1129"
DONE = ("completed", "uat_passed", "uat_exhausted", "uat_stalled")
ESC = "\x1b[?2004l\x1b[?2004h"
res = defaultdict(list)
for cond in ("c2-on", "c6-L2-on"):
    for summ in sorted((RUN / cond).glob("*/*/summary.json")):
        s = json.loads(summ.read_text()); dump = summ.parent / "conversation.jsonl.gz"
        g = "overflow" if s["termination"] == "context_exceeded" else ("completed" if s["termination"] in DONE else None)
        if not g or not dump.exists(): continue
        acts = {}; r = {"calls": 0, "args": 0, "echo": 0, "esc": 0, "all": 0, "capped": 0}
        for line in gzip.open(dump, "rt", encoding="utf-8"):
            e = json.loads(line); k = e.get("kind")
            if k == "ActionEvent":
                acts[e.get("tool_call_id")] = e; r["all"] += len((e.get("tool_call") or {}).get("arguments") or "")
            elif k == "ObservationEvent":
                c = (e.get("observation") or {}).get("content")
                obs = c if isinstance(c, str) else "".join(x.get("text", "") for x in c or [] if isinstance(x, dict))
                r["all"] += len(obs)
                cmd = ((acts.get(e.get("tool_call_id")) or {}).get("action") or {}).get("command") or ""
                if e.get("tool_name") == "terminal" and "<<" in cmd:
                    r["calls"] += 1; r["args"] += len(cmd); r["echo"] += len(obs); r["esc"] += obs.count(ESC) * len(ESC); r["capped"] += len(obs) >= 29900
        res[(cond, g)].append(r)
for (cond, g), rs in sorted(res.items()):
    m = lambda k: st.mean(r[k] for r in rs)
    print(f"{cond:9} {g:9} n={len(rs):3} heredoc calls {m('calls'):5.1f}  args {m('args')/1000:5.1f}K  echoed output {m('echo')/1000:6.1f}K"
          f" (escape codes {m('esc')/1000:5.1f}K, capped at 30000 {m('capped'):.1f})  echo share of all tool chars {sum(r['echo'] for r in rs)/sum(r['all'] for r in rs):.0%}")

# tokens of the echoed heredoc outputs in the overflow rollouts (9B tokenizer through lb_proxy), against the
# context limit: how much room removing the echo would have given
if __name__ == "__main__":
    import urllib.request
    url, model = "http://127.0.0.1:18001/tokenize", "qwen3_5-9b-base"
    def tok(t):
        req = urllib.request.Request(url, data=json.dumps({"model": model, "prompt": t}).encode(), headers={"Content-Type": "application/json"})
        return int(json.loads(urllib.request.urlopen(req, timeout=300).read())["count"])
    for cond in ("c2-on", "c6-L2-on"):
        toks = []
        for summ in sorted((RUN / cond).glob("*/*/summary.json")):
            s = json.loads(summ.read_text()); dump = summ.parent / "conversation.jsonl.gz"
            if s["termination"] != "context_exceeded" or not dump.exists(): continue
            acts = {}; echo = []
            for line in gzip.open(dump, "rt", encoding="utf-8"):
                e = json.loads(line)
                if e.get("kind") == "ActionEvent": acts[e.get("tool_call_id")] = e
                elif e.get("kind") == "ObservationEvent" and e.get("tool_name") == "terminal":
                    cmd = ((acts.get(e.get("tool_call_id")) or {}).get("action") or {}).get("command") or ""
                    if "<<" in cmd:
                        c = e["observation"]["content"]; echo.append(c if isinstance(c, str) else "".join(x.get("text", "") for x in c))
            toks.append(tok("\n".join(echo)))
        toks.sort()
        print(f"{cond:9} overflow: echoed heredoc tokens median {toks[len(toks)//2]/1000:.0f}K, min {toks[0]/1000:.0f}K, max {toks[-1]/1000:.0f}K"
              f" = {st.median(toks)/262144:.0%} of the 262K limit; rollouts with >= 50K {sum(t >= 50000 for t in toks)}/{len(toks)}")
