"""User simulator Claude Sonnet 5.5 (full-qwen35-9b-p1-1129) vs Qwen3.8-Flash-Next (simq-qwen35-9b-1130) on the
same 10 tasks (out/launch/simq-indices-1130.txt), agent Qwen3.5-9B, everything else equal. Per condition: resolve
(C6 also before UAT), terminations, simulator behavior (answers by response type, reviews, tool errors, calls,
seconds), workflow (turns, clean stages), C6 recovery. Task names are written as T-labels."""

import json
import statistics as st
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from analyze import load_condition, mcnemar  # noqa: E402
from common import read_jsonl  # noqa: E402

RUNS = HERE / "out" / "runs"
NEW = "simq-qwen35-9b-1130"
OLD = "full-qwen35-9b-p1-1129"


def sim_stats(roll: Path) -> dict:
    c = Counter()
    errs = 0
    review = Counter()
    rtypes = Counter()
    for e in read_jsonl(roll / "simulator.jsonl"):
        ev = e.get("event")
        c[ev] += 1
        if ev == "tool":
            errs += bool(e.get("error"))
            if e.get("name") == "answer_question":
                rtypes[(e.get("input") or {}).get("response_type", "?")] += 1
        if ev == "review":
            review[e.get("decision")] += 1
    return {"tool_calls": c["tool"], "tool_errors": errs, "reviews": review, "answers": rtypes}


def main():
    out = {}
    for lab in ("c2-on", "c6-L2-on"):
        new = {r["iid"]: r for r in load_condition(RUNS / NEW / lab)}
        old = {r["iid"]: r for r in load_condition(RUNS / OLD / lab) if r["iid"] in new}
        labels = {iid: f"T{i + 1}" for i, iid in enumerate(sorted(new))}
        print(f"\n===== {lab}: n={len(new)} (old matched {len(old)})")
        res = {}
        for name, rows in (("claude", old), ("qwen", new)):
            S = [sim_stats(Path(r["dir"])) for r in rows.values()]
            ans = sum((s["answers"] for s in S), Counter())
            rev = sum((s["reviews"] for s in S), Counter())
            u = [r["summary"].get("simulator_usage") or {} for r in rows.values()]
            d = {
                "resolved": sum(bool(r["resolved"]) for r in rows.values()),
                "terms": Counter(r["summary"]["termination"] for r in rows.values()),
                "turns_mean": st.mean(r["turns"] for r in rows.values()),
                "answers": dict(ans),
                "reviews": dict(rev),
                "approve_rate": rev["approve"] / sum(rev.values()) if rev else None,
                "tool_errors": sum(s["tool_errors"] for s in S),
                "tool_calls": sum(s["tool_calls"] for s in S),
                "sim_calls_mean": st.mean(x.get("calls", 0) for x in u),
                "sim_seconds_mean": st.mean(x.get("seconds", 0) for x in u),
                "sim_out_tok_mean": st.mean(x.get("output_tokens", 0) for x in u),
                "all_clean": sum(all(not v for v in r["clean_stages"].values()) for r in rows.values() if r.get("clean_stages") is not None),
                "wall_min_mean": st.mean(r["summary"]["wall_seconds"] for r in rows.values()) / 60,
            }
            if lab.startswith("c6"):
                d["before_uat"] = sum(bool(r["uat"]) and bool(r["uat"][0]) for r in rows.values())
                recs = []
                for r in rows.values():
                    rc = r["recovery"]
                    n = len(rc["hidden"])
                    if n:
                        recs.append(len(rc["disclosed"]) / n)
                d["recovery_mean"] = st.mean(recs) if recs else None
            res[name] = d
            print(f"-- {name}: " + json.dumps(d, default=str, ensure_ascii=False))
        a = {iid: bool(old[iid]["resolved"]) for iid in new}
        b = {iid: bool(new[iid]["resolved"]) for iid in new}
        print("   McNemar (claude-only, qwen-only, p):", mcnemar(a, b))
        print("   per task (claude / qwen resolved, qwen term):")
        for iid in sorted(new):
            extra = ""
            if lab.startswith("c6"):
                ro, rn = old[iid]["recovery"], new[iid]["recovery"]
                f = lambda rc: f"{len(rc['disclosed'])}/{len(rc['hidden'])}"
                extra = f" recovery {f(ro)} -> {f(rn)} before-UAT {bool(old[iid]['uat'] and old[iid]['uat'][0])} -> {bool(new[iid]['uat'] and new[iid]['uat'][0])}"
            print(f"   {labels[iid]}: {bool(old[iid]['resolved'])} -> {bool(new[iid]['resolved'])} ({old[iid]['summary']['termination']} -> {new[iid]['summary']['termination']}){extra}")
        out[lab] = {**res, "per_task": {labels[i]: {"claude": bool(old[i]["resolved"]), "qwen": bool(new[i]["resolved"])} for i in new}}
    (Path(__file__).parent / "compare_sim.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
