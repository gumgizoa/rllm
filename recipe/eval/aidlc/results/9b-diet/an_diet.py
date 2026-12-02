import json, statistics as st
from collections import Counter, defaultdict
R9=json.load(open('rows.json')); R8=json.load(open('../analysis-1124/rows.json'))
S=["RE","RA","WP","AD","FD","CGP","CG","BT","post"]
BUD={"context_exceeded","step_limit"}
def med(x): return int(st.median(x)) if x else 0
for tag,R in (("9B",R9),("3.8",R8)):
    for c in ("C2","C6"):
        rows=list(R[c].values()); n=len(rows)
        res=sum(bool(r["resolved"]) for r in rows)
        term=Counter(r["term"] for r in rows)
        fails=[r for r in rows if not r["resolved"]]
        fterm=Counter(("budget" if r["term"] in BUD else r["term"]) for r in fails)
        print(f"== {tag} {c}: resolved {res}/{n}; fails by end {dict(fterm)}")
        # stage cost
        line=[]
        for s in S:
            ctx=[r["stages"].get(s,{}).get("ctx_added",0) for r in rows]; stp=[r["stages"].get(s,{}).get("steps",0) for r in rows]; tu=[r["stages"].get(s,{}).get("turns",0) for r in rows]
            line.append(f"{s}:{int(st.mean(stp))}st/{int(st.mean(ctx)/1000)}K/{st.mean(tu):.1f}t")
        print("  stage mean steps/ctx/turns:", " ".join(line))
        print("  steps median", med([r["steps"] for r in rows]), "peak ctx median", med([r["peak_ctx"] for r in rows]), "turns median", med([r["turns"] for r in rows]))
        # where budget failures die
        die=Counter()
        for r in rows:
            if r["term"] in BUD:
                last=[s for s in S if r["stages"].get(s,{}).get("turns")]
                die[last[-1] if last else "?"]+=1
        print("  budget ends: last stage", dict(die), "| unknown-stage turns", sum(r["stages"].get("?",{}).get("turns",0) for r in rows))
        # replies
        rep=Counter()
        for r in rows: rep.update(r.get("replies") or {})
        print("  replies", dict(rep.most_common()))
        dev=Counter(); recv=Counter()
        for r in rows:
            for s,v in (r.get("wf") or {}).items():
                if v["dev"]!="none": dev[(s,v["dev"])]+=1; recv[v["rec"]]+=1
        bys=Counter(); 
        for (s,d),k in dev.items(): bys[s]+=k
        print("  deviations by stage", dict(bys), "types", dict(Counter({d:k for (s,d),k in dev.items()})), "recovery", dict(recv))
        auto=sum(1 for r in rows for v in (r.get("wf") or {}).values() if "auto" in v["approval_kinds"])
        print("  auto approvals", auto, "| questions mean %.1f"%st.mean([r.get("questions",0) for r in rows]))
