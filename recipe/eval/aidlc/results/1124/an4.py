import json, glob
from collections import Counter
from pathlib import Path
c = Counter(); dis = []; dev = Counter(); rep = Counter(); presented = Counter()
for lab in ("c2-on", "c6-L2-on"):
    for roll in glob.glob(f"out/runs/full-flash-next-1124/{lab}/*/*/"):
        for f in sorted(glob.glob(roll + "records/turn-*.json")):
            r = json.load(open(f)); j = r.get("judge") or {}
            c[lab, "turns"] += 1
            if not j.get("called"): c[lab, "judge_not_called"] += 1; continue
            o = j.get("output")
            if o is None: c[lab, "judge_failed"] += 1; continue
            if o.get("undeterminable"): c[lab, "undeterminable"] += 1
            if o.get("workflow_ignored"): c[lab, "workflow_ignored"] += 1
            h = (r.get("observation") or {}).get("heading")
            p = r.get("presentation") or {}
            presented[lab, o["presentation"]] += 1
            if p.get("headingless"): c[lab, "headingless_approval"] += 1
            # heading says stage X complete but judge disagrees
            if h and (o["presentation"] != "approval"):
                c[lab, "heading_but_not_approval"] += 1; dis.append((lab, f, h, o["presentation"], o["rationale"][:200]))
            if r.get("expected_stage") and o.get("presentation_stage") and o["presentation"] == "approval" and o["presentation_stage"] != r["expected_stage"]:
                c[lab, "presented_other_stage"] += 1
            for d in r.get("deviations") or []: dev[lab, d.get("kind") if isinstance(d, dict) else str(d)] += 1
            rep[lab, (r.get("reply") or {}).get("type")] += 1
print(dict(c)); print(dict(presented)); print(dict(dev))
for x in dis[:12]: print(x[0], Path(x[1]).name, "|", x[2], "|", x[3], "|", x[4])
