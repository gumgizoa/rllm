"""Which terminal commands fill the context (full-qwen35-9b-p1-1129): chars of command arguments and of
their outputs by command kind, overflow (context_exceeded) vs completed rollouts, from conversation.jsonl.gz.
Chars, not tokens (about 3-4 chars per token)."""
import gzip, json, re, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]; RUN = HERE / "out/runs/full-qwen35-9b-p1-1129"
sys.path.insert(0, str(HERE))
from context_breakdown import TEST_RE  # noqa: E402
DONE = ("completed", "uat_passed", "uat_exhausted", "uat_stalled")

def kind(cmd: str) -> str:
    c = cmd.strip()
    if "/opt/aidlc-swe" in c: return "read rules"
    if re.search(r"(cat|tee)\s*>+\s*\S+.*<<|<<\s*['\"]?EOF", c): return "write file (heredoc)" + (" docs" if "aidlc-docs" in c else " code")
    if "aidlc-docs" in c: return "docs other"
    if TEST_RE.search(c): return "run tests"
    if re.match(r"(cd [^;&]+(&&|;)\s*)?(python3?|node|go run)\s+-c|python3? - <<", c): return "inline script"
    if re.match(r"(cd [^;&]+(&&|;)\s*)?(cat|head|tail|sed -n|nl|less)\b", c): return "read code file"
    if re.match(r"(cd [^;&]+(&&|;)\s*)?(grep|rg|find|ls|tree)\b", c): return "search/list"
    if re.match(r"(cd [^;&]+(&&|;)\s*)?git\b", c): return "git"
    return "other"

agg = {}
for cond in ("c2-on", "c6-L2-on"):
    for summ in sorted((RUN / cond).glob("*/*/summary.json")):
        s = json.loads(summ.read_text()); dump = summ.parent / "conversation.jsonl.gz"
        if not dump.exists(): continue
        g = "overflow" if s["termination"] == "context_exceeded" else ("completed" if s["termination"] in DONE else None)
        if not g: continue
        acts = {}; a = agg.setdefault((cond, g), {"n": 0, "args": Counter(), "obs": Counter(), "calls": Counter(), "fe_obs": 0, "fe_args": 0, "big": Counter()})
        a["n"] += 1
        for line in gzip.open(dump, "rt", encoding="utf-8"):
            e = json.loads(line); k = e.get("kind")
            if k == "ActionEvent":
                acts[e.get("tool_call_id")] = e
                if e.get("tool_name") == "terminal":
                    cmd = (e.get("action") or {}).get("command") or ""
                    a["args"][kind(cmd)] += len(cmd); a["calls"][kind(cmd)] += 1
                elif e.get("tool_name") == "file_editor":
                    a["fe_args"] += len((e.get("tool_call") or {}).get("arguments") or "")
            elif k == "ObservationEvent":
                content = (e.get("observation") or {}).get("content")
                obs = content if isinstance(content, str) else "".join(c.get("text", "") for c in content or [] if isinstance(c, dict))
                if e.get("tool_name") == "terminal":
                    cmd = ((acts.get(e.get("tool_call_id")) or {}).get("action") or {}).get("command") or ""
                    a["obs"][kind(cmd)] += len(obs)
                    if len(obs) > 20000: a["big"][kind(cmd)] += 1
                elif e.get("tool_name") == "file_editor":
                    a["fe_obs"] += len(obs)
for (cond, g), a in sorted(agg.items()):
    n = a["n"]; tot = sum(a["obs"].values()) + sum(a["args"].values()) + a["fe_obs"] + a["fe_args"]
    print(f"== {cond} {g} n={n}: mean chars per rollout {tot/n/1000:.0f}K (file_editor obs {a['fe_obs']/n/1000:.0f}K args {a['fe_args']/n/1000:.0f}K)")
    for k in sorted(set(a["obs"]) | set(a["args"]), key=lambda k: -(a["obs"][k] + a["args"][k])):
        print(f"   {k:26} calls {a['calls'][k]/n:5.1f}  output {a['obs'][k]/n/1000:6.1f}K  args {a['args'][k]/n/1000:5.1f}K  outputs >20K chars {a['big'][k]/n:.2f}")
