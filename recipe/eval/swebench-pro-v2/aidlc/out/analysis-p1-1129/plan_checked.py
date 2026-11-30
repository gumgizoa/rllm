"""Why CG plan_checked fails: classify each rollout's final code-generation-plan.md (from aidlc-docs.tar.gz)
by its step items (compliance.STEP_ITEM): missing plan, no step items, 0 checked, some, all checked, and
cross with how far the workflow got (CG approved, BT approved), the termination, and resolve."""
import json, re, sys, tarfile
from collections import Counter
from pathlib import Path
sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(Path(__file__).parent))
from compare import rollouts  # noqa: E402
from aidlc_exp.compliance import STEP_ITEM, CGP_PLAN  # noqa: E402
ANY_BOX = re.compile(r"^\s*[-*+]\s+\[([ xX])\]", re.M)

def plan_text(roll):
    if not (roll / "aidlc-docs.tar.gz").exists():
        return None
    with tarfile.open(roll / "aidlc-docs.tar.gz") as t:
        for m in t.getmembers():
            if m.name.endswith("code-generation-plan.md"):
                return t.extractfile(m).read().decode("utf-8", "replace")
    return None

out = {}
for run in ("old", "new"):
    for lab in ("c2-on", "c6-L2-on"):
        rows = []
        for iid, (roll, s, v) in rollouts(run, lab).items():
            st = s["workflow"]["stages"]; txt = plan_text(roll)
            steps = [m.group(1) for m in STEP_ITEM.finditer(txt or "")]
            boxes = [m.group(1) for m in ANY_BOX.finditer(txt or "")]
            done = sum(x != " " for x in steps)
            cls = ("no_plan" if txt is None else "no_step_items" if not steps else
                   "all" if done == len(steps) else "none" if done == 0 else "some")
            appr = lambda k: any(a["kind"] in ("simulator", "script") for a in st.get(k, {}).get("approvals", []))
            item = (st.get("CG", {}).get("compliance", {}).get("plan_checked", {}).get("at_end") or {}).get("value")
            rows.append({"iid": iid, "cls": cls, "steps": len(steps), "done": done, "boxes": len(boxes),
                         "boxes_done": sum(x != " " for x in boxes), "item": item, "cg_appr": appr("CG"),
                         "cg_auto": any(a["kind"] == "auto" for a in st.get("CG", {}).get("approvals", [])),
                         "bt_appr": appr("BT"), "term": s["termination"], "resolved": bool(v),
                         "cg_turns": len(st.get("CG", {}).get("turns", {}).get("requests", []))})
        out[f"{run}/{lab}"] = rows
        print("==", run, lab, "item", Counter(r["item"] for r in rows))
        print("  class", Counter(r["cls"] for r in rows))
        for c in ("all", "some", "none", "no_step_items", "no_plan"):
            rs = [r for r in rows if r["cls"] == c]
            if rs:
                print(f"  {c:14} n={len(rs):3} CG approved {sum(r['cg_appr'] for r in rs):3} BT approved {sum(r['bt_appr'] for r in rs):3}"
                      f" budget {sum(r['term'] in ('context_exceeded','step_limit','agent_timeout') for r in rs):3} resolved {sum(r['resolved'] for r in rs):3}"
                      f" other boxes ticked {sum(r['boxes_done'] > r['done'] for r in rs)}")
(Path(__file__).parent / "plan_checked.json").write_text(json.dumps(out, indent=1))
