"""Second step for plan_checked: for the new run, whether the agent touched the plan after its approval, in
which stage the ticks happened, whether the code was written before the plan (code_before_cgp), and how
many CG turns there were. The CG gate does not send plan_checked back (compliance.structure has only
code_changed for CG), so the agent gets no feedback on unticked steps."""
import json, sys
from collections import Counter
from pathlib import Path
sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(Path(__file__).parent))
from compare import rollouts  # noqa: E402
P = json.loads((Path(__file__).parent / "plan_checked.json").read_text())
for lab in ("c2-on", "c6-L2-on"):
    R = rollouts("new", lab); cls = {r["iid"]: r for r in P[f"new/{lab}"]}
    agg = Counter()
    for iid, (roll, s, v) in R.items():
        c = cls[iid]["cls"]; st = s["workflow"]["stages"]
        cgp_appr = min([a["turn"] for a in st["CGP"]["approvals"]] or [10**9])
        recs = {}
        for p in (roll / "records").glob("turn-*.json"):
            r = json.loads(p.read_text()); recs[r["turn"]] = r.get("actual_stage")
        touched = []; code_turns_after = 0
        for line in (roll / "events.jsonl").open():
            e = json.loads(line)
            if e.get("kind") != "turn" or e["turn"] <= cgp_appr: continue
            ch = e.get("changes") or []
            if any(p.endswith("code-generation-plan.md") for _, p in ch): touched.append(recs.get(e["turn"]))
            code_turns_after += any(not p.startswith("aidlc-docs") for _, p in ch)
        agg[(c, "n")] += 1
        agg[(c, "plan_touched_after_approval")] += bool(touched)
        agg[(c, "code_before_cgp")] += bool(s["workflow"].get("code_before_cgp"))
        agg[(c, "cgp_never_approved")] += cgp_appr == 10**9
        agg[(c, "code_turns_after_cgp=1")] += code_turns_after == 1
        for t in set(touched): agg[(c, f"touched_in_{t}")] += 1
    print("==", lab)
    for c in ("all", "some", "none", "no_step_items", "no_plan"):
        print(" ", c, {k[1]: v for k, v in sorted(agg.items()) if k[0] == c})

# third step: did the agent re-read the Code Generation rule in its Part 2 turns, and the context at that point
print("== rule read and context in the turns after the plan approval")
for lab in ("c2-on", "c6-L2-on"):
    R = rollouts("new", lab); cls = {r["iid"]: r for r in P[f"new/{lab}"]}
    agg = {}
    for iid, (roll, s, v) in R.items():
        c = cls[iid]["cls"]
        if c not in ("all", "some", "none"): continue
        cgp_appr = min([a["turn"] for a in s["workflow"]["stages"]["CGP"]["approvals"]] or [10**9])
        read = False; ctx = None
        for line in (roll / "events.jsonl").open():
            e = json.loads(line)
            if e.get("kind") != "turn" or e["turn"] <= cgp_appr: continue
            if ctx is None: ctx = (e.get("prompt_tokens") or [0])[0]
            read |= "construction/code-generation.md" in str(e.get("commands"))
        a = agg.setdefault(c, {"n": 0, "read_rule": 0, "ctx": []}); a["n"] += 1; a["read_rule"] += read
        if ctx: a["ctx"].append(ctx)
    for c, a in agg.items():
        x = sorted(a["ctx"]); print(" ", lab, c, "n", a["n"], "re-read code-generation.md", a["read_rule"], "median ctx at Part 2 start", x[len(x) // 2] if x else None)
