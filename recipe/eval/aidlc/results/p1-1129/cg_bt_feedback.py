"""Why rollouts loop in Code Generation and Build and Test (full-qwen35-9b-p1-1129).

For every non-UAT turn whose stage is CG or BT: the reply type (simulator/script review, fallback,
warning), and for review items their source (simulator = hidden-requirement check against the atoms,
script = gate checks), the atom (id, visibility, kind) and whether the same atom was already sent to the
agent earlier in the rollout (a repeat = the agent did not implement feedback it had). Script items are
grouped by their text. Overflow (context_exceeded) vs completed rollouts."""
import json, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]; RUN = HERE / "out/runs/full-qwen35-9b-p1-1129"
sys.path.insert(0, str(HERE))
from common import rollout_atoms_dir  # noqa: E402
DONE = ("completed", "uat_passed", "uat_exhausted", "uat_stalled")

def script_kind(text):
    t = text.lower()
    if "don't see any change" in t: return "no code change"
    if "section" in t: return "missing section"
    if "step items" in t or "format" in t: return "plan format"
    if "test" in t: return "tests"
    return "other: " + text[:60]

for cond in ("c2-on", "c6-L2-on"):
    agg = defaultdict(lambda: {"n": 0, "turns": Counter(), "reply": Counter(), "src": Counter(), "kind": Counter(), "repeat": Counter(), "script": Counter(), "items_per_review": []})
    for summ in sorted((RUN / cond).glob("*/*/summary.json")):
        s = json.loads(summ.read_text()); roll = summ.parent
        g = "overflow" if s["termination"] == "context_exceeded" else ("completed" if s["termination"] in DONE else "other")
        atoms = {a["id"]: a for a in json.loads((rollout_atoms_dir(roll) / s["instance_id"] / "atoms.json").read_text())["atoms"]}
        a = agg[g]; a["n"] += 1; sent = Counter()
        recs = sorted((json.loads(p.read_text()) for p in (roll / "records").glob("turn-*.json")), key=lambda r: r["turn"])
        for r in recs:
            stg = r.get("actual_stage"); rp = r.get("reply") or {}; rv = r.get("review") or {}
            items = rv.get("items") or []
            if stg in ("CG", "BT"):
                a["turns"][stg] += 1
                a["reply"][(stg, rp.get("type"))] += 1
                if rp.get("type") == "review" and rv.get("decision") == "request_changes":
                    a["items_per_review"].append(len(items))
                for it in items:
                    src = it.get("source"); a["src"][(stg, src)] += 1
                    if src == "simulator":
                        at = atoms.get(it.get("atom_id"), {})
                        a["kind"][(stg, at.get("visibility"), at.get("hidden_kind", "-") if at.get("visibility") == "hidden" else "-")] += 1
                        a["repeat"][(stg, "repeat" if sent[it.get("atom_id")] else "first")] += 1
                    else:
                        a["script"][(stg, script_kind(it.get("correction") or it.get("text") or json.dumps(it)))] += 1
            for it in items:
                if it.get("source") == "simulator": sent[it.get("atom_id")] += 1
    for g in ("completed", "overflow"):
        a = agg[g]; n = a["n"]
        print(f"== {cond} {g} n={n}: CG turns/rollout {a['turns']['CG']/n:.1f}, BT turns/rollout {a['turns']['BT']/n:.1f}, items per change request median {st.median(a['items_per_review']) if a['items_per_review'] else 0}")
        for stg in ("CG", "BT"):
            print(f"   {stg} replies:", {k[1]: v for k, v in a["reply"].most_common() if k[0] == stg})
            print(f"   {stg} item source:", {k[1]: v for k, v in a["src"].items() if k[0] == stg},
                  "| simulator atoms (visibility, kind):", {f"{k[1]}/{k[2]}": v for k, v in a["kind"].most_common() if k[0] == stg},
                  "| first/repeat:", {k[1]: v for k, v in a["repeat"].items() if k[0] == stg})
            sc = {k[1]: v for k, v in a["script"].most_common() if k[0] == stg}
            if sc: print(f"   {stg} script items:", sc)
