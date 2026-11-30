"""Why rollouts of full-qwen35-9b-p1-1129 exceed the context (262144 tokens, no condenser).

1. Content: the last prompt split by content class (context_breakdown.json, written by
   context_breakdown.py with the 9B tokenizer), overflow rollouts vs the rest, per condition.
2. Stages: context added per stage (growth of the last prompt token count of each turn, by the turn's stage),
   number of turns per stage and change requests, overflow vs rollouts that completed the workflow.
3. Where the overflow happened: the stage of the last turn and how far the workflow got.
4. Repeated reads: terminal commands that print the same aidlc-docs or rules file again.
"""
import json, re, statistics as st
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]; RUN = HERE / "out/runs/full-qwen35-9b-p1-1129"
STAGES = ("RE", "RA", "AD", "FD", "CGP", "CG", "BT", "post", "UAT")
BUDGET = {"context_exceeded"}
med = lambda xs: st.median(xs) if xs else 0

cb = json.loads((RUN / "context_breakdown.json").read_text())
print("== 1. last prompt by content (mean tokens)")
for cond in ("c2-on", "c6-L2-on"):
    for grp, sel in (("overflow", lambda r: r["termination"] in BUDGET), ("other", lambda r: r["termination"] not in BUDGET)):
        rs = [r for r in cb if r["condition"] == cond and sel(r)]
        tot = defaultdict(int)
        for r in rs:
            for k, v in r["parts"].items():
                tot[k] += v
        top = sorted(tot.items(), key=lambda kv: -kv[1])[:9]
        print(f"  {cond:9} {grp:8} n={len(rs):3} mean sum {sum(tot.values())/max(1,len(rs))/1000:.0f}K: " + ", ".join(f"{k} {v/max(1,len(rs))/1000:.0f}K" for k, v in top))

def per_turn(roll):
    ev = [json.loads(l) for l in (roll / "events.jsonl").open()]
    T = {e["turn"]: e for e in ev if e.get("kind") == "turn"}
    out = []; prev = 0
    for t in sorted(T):
        pt = T[t].get("prompt_tokens") or []
        p = roll / "records" / f"turn-{t}.json"
        rec = json.loads(p.read_text()) if p.exists() else {}
        stg = rec.get("actual_stage") or rec.get("expected_stage")
        stg = "post" if stg in ("done", None, "unknown") and rec.get("expected_stage") == "done" else stg
        last = pt[-1] if pt else prev
        out.append({"t": t, "stage": stg, "add": max(0, last - prev), "steps": len(pt), "reply": (rec.get("reply") or {}).get("type"),
                    "cmds": T[t].get("commands")})
        prev = last
    return out

print("\n== 2. context added per stage (median over rollouts, K tokens; turns in brackets)")
for cond in ("c2-on", "c6-L2-on"):
    groups = defaultdict(list); last_stage = Counter(); reached = Counter()
    for summ in sorted((RUN / cond).glob("*/*/summary.json")):
        s = json.loads(summ.read_text()); pt = per_turn(summ.parent)
        g = "overflow" if s["termination"] in BUDGET else ("completed" if s["termination"] in ("completed", "uat_passed", "uat_exhausted", "uat_stalled") else "other")
        add = defaultdict(int); turns = Counter(); reqs = Counter()
        for x in pt:
            add[x["stage"]] += x["add"]; turns[x["stage"]] += 1; reqs[x["stage"]] += x["reply"] == "review"
        groups[g].append((add, turns, reqs, s))
        if g == "overflow":
            last_stage[pt[-1]["stage"] if pt else None] += 1
            wf = s["workflow"]["stages"]
            reached["BT approved" if any(a["kind"] in ("simulator", "script") for a in wf["BT"]["approvals"]) else
                    "CG approved" if any(a["kind"] in ("simulator", "script") for a in wf["CG"]["approvals"]) else
                    "CGP approved" if wf["CGP"]["approvals"] else "before CGP"] += 1
    for g in ("overflow", "completed"):
        rows = groups[g]
        if not rows: continue
        cells = [f"{k} {med([r[0].get(k, 0) for r in rows])/1000:.0f}K({med([r[1].get(k, 0) for r in rows]):.0f})" for k in STAGES if any(k in r[1] for r in rows)]
        tot = med([sum(r[0].values()) for r in rows]); nt = med([sum(r[1].values()) for r in rows])
        print(f"  {cond:9} {g:9} n={len(rows):3} total {tot/1000:.0f}K in {nt:.0f} turns | " + ", ".join(cells))
    print(f"  {cond:9} overflow: stage of last turn {dict(last_stage)}; furthest {dict(reached)}")

print("\n== 3. review turns (change requests and approvals sent) per rollout, overflow vs completed")
for cond in ("c2-on", "c6-L2-on"):
    for g in ("overflow", "completed"):
        rows = []
        for summ in sorted((RUN / cond).glob("*/*/summary.json")):
            s = json.loads(summ.read_text())
            gg = "overflow" if s["termination"] in BUDGET else ("completed" if s["termination"] in ("completed", "uat_passed", "uat_exhausted", "uat_stalled") else "other")
            if gg != g: continue
            wf = s["workflow"]["stages"]
            rows.append((sum(v["counters"]["change_requests"] for v in wf.values()), sum(v["counters"]["question_rounds"] for v in wf.values()),
                         sum(any(a["kind"] == "auto" for a in v["approvals"]) for v in wf.values())))
        print(f"  {cond:9} {g:9} n={len(rows):3} change requests median {med([r[0] for r in rows])} mean {st.mean(r[0] for r in rows):.1f}; question rounds mean {st.mean(r[1] for r in rows):.1f}; auto approvals mean {st.mean(r[2] for r in rows):.1f}")

print("\n== 4. repeated reads of the same aidlc-docs / rules file (cat/head/sed of a path seen before)")
READ = re.compile(r"(?:cat|head|tail|sed -n [^ ]+|less)\s+([^\s|;&'\"]+\.md)")
for cond in ("c2-on", "c6-L2-on"):
    for g in ("overflow", "completed"):
        reps = []; firsts = []
        for summ in sorted((RUN / cond).glob("*/*/summary.json")):
            s = json.loads(summ.read_text())
            gg = "overflow" if s["termination"] in BUDGET else ("completed" if s["termination"] in ("completed", "uat_passed", "uat_exhausted", "uat_stalled") else "other")
            if gg != g: continue
            seen = Counter()
            for x in per_turn(summ.parent):
                for m in READ.finditer(str(x["cmds"])):
                    seen[m.group(1)] += 1
            reps.append(sum(v - 1 for v in seen.values())); firsts.append(len(seen))
        print(f"  {cond:9} {g:9} distinct .md files read median {med(firsts)}, repeated reads median {med(reps)} mean {st.mean(reps):.1f}")
