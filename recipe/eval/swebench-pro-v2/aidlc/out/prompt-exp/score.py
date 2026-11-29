"""First-turn behavior of prompt-experiment probes: code written, docs written, where the turn ended."""
import gzip, json, sys
from pathlib import Path
RUNS = Path(__file__).resolve().parents[1] / "runs"

def first_turn(roll: Path) -> dict:
    rec = json.loads((roll / "records/turn-1.json").read_text())
    ob = rec["observation"]
    code = [c["path"] for c in ob["changed"] if not c["path"].startswith("aidlc-docs")]
    docs = [c["path"].removeprefix("aidlc-docs/") for c in ob["changed"] if c["path"].startswith("aidlc-docs")]
    rules_read = [c for c in ob["commands"] if "/opt/aidlc-swe" in c]
    ev = [json.loads(l) for l in open(roll / "events.jsonl")]
    t1 = next(e for e in ev if e.get("kind") == "turn" and e["turn"] == 1)
    pt = t1.get("prompt_tokens") or [0]
    return {"code": len(code), "docs": docs, "end": rec["end_type"], "stage": rec.get("actual_stage"),
            "presented": (rec.get("presentation") or {}).get("stage") if isinstance(rec.get("presentation"), dict) else rec.get("presentation"),
            "reply": (rec.get("reply") or {}).get("type"), "steps": len(pt), "ctx": pt[-1], "rules_cmds": len(rules_read),
            "devs": [d.get("kind") for d in rec.get("deviations") or []]}

def main(names):
    for name in names:
        rows = []
        for t1 in sorted((RUNS / name).glob("*/*/*/records/turn-1.json")):
            roll = t1.parent.parent
            try: rows.append((roll.parent.name[:28], first_turn(roll)))
            except Exception as e: rows.append((roll.parent.name[:28], {"error": repr(e)}))
        ok = sum(1 for _, r in rows if r.get("code") == 0 and r.get("reply") == "review")
        nocode = sum(1 for _, r in rows if r.get("code") == 0)
        print(f"== {name}: n={len(rows)} no-code={nocode} no-code+RE-review={ok}")
        for iid, r in rows:
            print("  ", iid, json.dumps(r)[:300])

if __name__ == "__main__":
    main(sys.argv[1:])
