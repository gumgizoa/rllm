import json, statistics as st
from collections import Counter, defaultdict
R = json.load(open(__file__.rsplit("/",1)[0] + "/rows.json"))
K = lambda x: f"{x/1000:.0f}K"
def q(xs, p): xs = sorted(xs); return xs[min(len(xs)-1, int(p*len(xs)))] if xs else 0
OVER = ("context", "budget", "step")
for c in ("C2", "C6"):
    print(f"\n######## {c}")
    for run in ("old", "new"):
        d = R[run][c]; rows = list(d.values())
        term = Counter(r["term"] for r in rows)
        res = sum(bool(r["resolved"]) for r in rows)
        pre = sum(1 for r in rows if r["uat"] and r["uat"][0]) if c == "C6" else None
        pk = [r["peak"] for r in rows]
        print(f"[{run}] resolved {res}/31" + (f" (UAT round0 pass {pre})" if pre is not None else "") + f" term {dict(term)}")
        print(f"   peak med {K(st.median(pk))} p90 {K(q(pk,.9))} max {K(max(pk))} | >240K {sum(p>240000 for p in pk)} | base med {K(st.median(r['base'] for r in rows))}")
        print(f"   turns med {st.median(r['turns'] for r in rows)} steps med {st.median(r['steps'] for r in rows)} agent_s med {st.median(r['agent_s'] or 0 for r in rows):.0f}")
        S = ["WD","RE","RA","WP","AD","FD","CGP","CG","BT","post"]
        print("   stage ctx add med:", " ".join(f"{s}:{K(st.median([r['stages_ctx'].get(s,{}).get('add',0) for r in rows]))}" for s in S if any(s in r['stages_ctx'] for r in rows)))
        print("   stage steps med:", " ".join(f"{s}:{st.median([r['stages_ctx'].get(s,{}).get('steps',0) for r in rows])}" for s in S if any(s in r['stages_ctx'] for r in rows)))
        pre_cg = []
        for r in rows:
            pt = r["per_turn"]; i = next((k for k,t in enumerate(pt) if t["stage"] in ("CG",)), None)
            if i: pre_cg.append(pt[i-1]["last"])
        print(f"   ctx before CG med {K(st.median(pre_cg))} p90 {K(q(pre_cg,.9))} n{len(pre_cg)}")
        rep = Counter(); warn = Counter(); devs = Counter(); rev = Counter(); appr = Counter(); items = defaultdict(Counter); comp = defaultdict(Counter); qrej = Counter()
        for r in rows:
            rep.update(r["replies"]); warn.update(r["warn"]); qrej.update(r["qrej"])
            for dv in r["devs"]: devs[(dv.get("stage"), dv.get("kind") or dv.get("type") or dv.get("deviation"))] += 1
            for k, v in r["reviews"].items(): rev[k] += v
            for s, w in r["wf"].items():
                for a in w["approval_kinds"]: appr[(s, a)] += 1
                if w["dev"] != "none": devs[(s, "wf:" + w["dev"])] += 1
                for ck, cv in w["comp"].items(): comp[f"{s}.{ck}"][cv] += 1
            for k, v in r["turn_items"].items():
                for vv, n in v.items(): items[k][vv] += n
        print("   replies", dict(rep)); print("   warnings", dict(warn)); print("   q rejected", dict(qrej))
        print("   deviations", dict(devs))
        print("   approvals", {f"{a}:{b}": n for (a,b), n in sorted(appr.items())})
        rc = Counter(); 
        for k, v in rev.items():
            s, dec, kind = k.split("|")
            if dec != "approve": rc[f"{s}:{dec}:{kind}"] += v
        print("   non-approve reviews", dict(rc))
        print("   turn items non-pass", {k: {vv: n for vv, n in v.items() if vv not in ("pass", "n/a")} for k, v in items.items() if any(vv not in ("pass","n/a") for vv in v)})
        print("   stage compliance non-pass at end", {k: {vv: n for vv, n in v.items() if vv not in ("pass","n/a",None)} for k, v in sorted(comp.items()) if any(vv not in ("pass","n/a",None) for vv in v)})
        qs = [r["questions"] for r in rows]; resp = Counter()
        for r in rows: resp.update(r["resp"])
        print(f"   sim questions med {st.median(qs)} total {sum(qs)} resp {dict(resp)}")
        if c == "C6":
            h = sum(r["rec"]["hidden"] for r in rows); dd = sum(r["rec"]["disclosed"] for r in rows); fg = Counter()
            for r in rows: fg.update(r["rec"]["first_gate"])
            print(f"   recovery {dd}/{h} = {dd/h:.0%}  first gate {dict(sorted(fg.items()))}")
        docs = Counter(); 
        for r in rows:
            for k, v in r["doc_bytes"].items(): docs[k] += v
        print("   docs bytes total/31:", {k: round(v/31) for k, v in sorted(docs.items(), key=lambda kv: -kv[1])[:12]})
# per task changes
print("\n######## per task")
for c in ("C2", "C6"):
    for T in sorted(R["old"][c], key=lambda t: int(t[1:])):
        o, n = R["old"][c][T], R["new"][c].get(T)
        if not n: continue
        print(f"{c} {T:4} old {str(o['resolved'])[0]} {o['term'][:14]:14} peak {K(o['peak']):>5} | new {str(n['resolved'])[0]} {n['term'][:14]:14} peak {K(n['peak']):>5}")
