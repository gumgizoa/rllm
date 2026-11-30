"""Process-only compliance (no document format items): a stage is executed as intended ("clean") when
(1) it was not skipped, merged or abandoned (deviation none), (2) it was approved by the simulator or the
gate script, not auto-approved after the review rounds ran out, and (3) before Code Generation it changed
no repository code (code_turns 0 for RE..CGP). Per rollout: share of clean stages and whether all are."""
import json, sys
from collections import Counter
from pathlib import Path
sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(Path(__file__).parent))
from compare import rollouts  # noqa: E402
PRE_CG = ("RE", "RA", "WP", "AD", "FD", "CGP")
STAGES = ("RE", "RA", "WP", "AD", "FD", "CGP", "CG", "BT")
for run in ("old", "new"):
    for lab in ("c2-on", "c6-L2-on"):
        per = Counter(); fail = Counter(); shares = []; allclean = 0; res_clean = [0, 0]; res_not = [0, 0]
        for iid, (roll, s, v) in rollouts(run, lab).items():
            st = {k: x for k, x in s["workflow"]["stages"].items() if k in STAGES}; ok = 0
            for k, x in st.items():
                why = []
                if x["deviation"] != "none": why.append(x["deviation"])
                kinds = [a["kind"] for a in x["approvals"]]
                if not any(kd in ("simulator", "script") for kd in kinds): why.append("auto" if "auto" in kinds else "not_approved")
                if k in PRE_CG and x["counters"]["code_turns"]: why.append("code")
                per[(k, not why)] += 1; ok += not why
                for w in why: fail[w] += 1
            sh = ok / len(st); shares.append(sh); allc = ok == len(st); allclean += allc
            b = res_clean if allc else res_not; b[0] += bool(v); b[1] += 1
        n = len(shares)
        print(f"== {run} {lab}: mean clean share {sum(shares)/n:.2f}, all stages clean {allclean}/{n}, resolve clean {res_clean[0]}/{res_clean[1]} vs not {res_not[0]}/{res_not[1]}")
        print("   per stage clean %:", {k: round(100 * per[(k, True)] / max(1, per[(k, True)] + per[(k, False)])) for k in STAGES if per[(k, True)] + per[(k, False)]})
        print("   failure reasons:", dict(fail))
