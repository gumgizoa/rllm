"""Stage 3 of the hidden-atom pipeline: the final atoms of every task, written to data/<task set>/<task id>/.

C6 (a feature task with atoms the probe never recovered):
  hidden_kind hidden     no probe sample recovered it
              partial    a sample of its last round recovered part of it
              derivable  control: DERIVABLE_RATE of the candidates round 1 recovered (with every candidate removed,
                         so they stay derivable whatever else is hidden; no extra probe), removed from the spec too
  agent_spec.md          the last probe spec without the derivable controls
  No atom text keeps another hidden or partial atom's own identifiers: they are reworded to neutral references
  (checked for preserved content); where an identifier is part of the atom's own content it stays and the pair is
  listed under summary.dependencies.
C2 (bug fixes, and feature tasks without such an atom): every atom visible, agent_spec.md = original_spec.md.

Files: atoms.json ({summary, atoms}), original_spec.md, agent_spec.md; per set c6-indices.txt / c2-indices.txt
(rLLM task indices for --task-indices).
"""

from __future__ import annotations

import json
import math
import random

from aidlc_exp.atoms.labels import load_labels
from aidlc_exp.atoms.llm import Logger, claude_json
from aidlc_exp.atoms.probe import identifier_hits, load_state, rewrite_spec, round_dir
from aidlc_exp.atoms.prompts import PRESERVE_SCHEMA, PRESERVE_SYSTEM, REFERENCE_SCHEMA, REFERENCE_SYSTEM
from aidlc_exp.atoms.tasks import AtomTask, TaskSet

DERIVABLE_RATE = 0.15
ATOM_FIELDS = ("id", "stage", "text", "original_text", "identifiers", "own_identifiers", "core_purpose", "test_coupled", "coupling_evidence", "visibility", "hidden_kind")


def hidden_kind(state: dict, h: str) -> str:
    last = [r for r in state["rounds"] if h in r["probed"]][-1]
    return "partial" if any(s["grades"][h]["verdict"] == "partial" for s in last["samples"]) else "hidden"


def foreign_refs(atoms: list[dict], hidden: set[str]) -> dict[str, dict[str, list[str]]]:
    """atom id -> {hidden atom id: its own identifiers that this atom's text contains}."""
    by_id = {a["id"]: a for a in atoms}
    out: dict[str, dict[str, list[str]]] = {}
    for a in atoms:
        for h in sorted(hidden - {a["id"]}):
            if hits := identifier_hits(by_id[h], a["text"]):
                out.setdefault(a["id"], {})[h] = hits
    return out


async def neutral_references(client, atoms: list[dict], protected: set[str], logger: Logger) -> tuple[dict[str, str], dict]:
    """Reword atom texts that carry another protected atom's own identifiers; returns texts and unresolved refs."""
    texts = {a["id"]: a["text"] for a in atoms}
    kept: dict[str, set[str]] = {}  # identifiers the rewording kept because they are the atom's own content

    def open_refs() -> dict[str, dict[str, list[str]]]:
        out = {}
        for i, r in foreign_refs([{**a, "text": texts[a["id"]]} for a in atoms], protected).items():
            r = {h: [x for x in ids if x not in kept.get(i, set())] for h, ids in r.items()}
            if r := {h: ids for h, ids in r.items() if ids}:
                out[i] = r
        return out

    refs, feedback = open_refs(), ""
    for attempt in range(3):
        if not refs:
            break
        todo = [{"id": i, "text": texts[i], "foreign_hidden": [{"atom": h, "identifiers": ids} for h, ids in r.items()]} for i, r in refs.items()]
        user = f"<atoms_to_reword>\n{json.dumps(todo, ensure_ascii=False, indent=1)}\n</atoms_to_reword>{feedback}"
        got = await claude_json(client, REFERENCE_SYSTEM, user, REFERENCE_SCHEMA, f"references{attempt}", logger)
        new = {x["id"]: x["text"].strip() for x in got["rewrites"] if x["id"] in refs}
        for x in got["rewrites"]:
            if x["id"] in refs:
                allowed = {i for ids in refs[x["id"]].values() for i in ids}
                kept.setdefault(x["id"], set()).update(k for k in x["kept"] if k in allowed)
        items = [{"id": i, "original": texts[i], "reworded": new[i], "replaced": sorted({x for ids in refs[i].values() for x in ids})} for i in new]
        pres = await claude_json(client, PRESERVE_SYSTEM, json.dumps(items, ensure_ascii=False, indent=1), PRESERVE_SCHEMA, f"preserve{attempt}", logger)
        lost = {r["id"]: r["lost"] for r in pres["results"] if not r["preserved"]}
        for r in pres["results"]:
            if r["preserved"] and r["id"] in new:
                texts[r["id"]] = new[r["id"]]
        refs = open_refs()
        problems = [f"{i}: still contains {r}" for i, r in refs.items()] + [f"{i}: lost its own information: {m}" for i, m in lost.items()]
        feedback = "\n\n<previous_attempt_problems>\n" + "\n".join(problems) + "\n</previous_attempt_problems>" if problems else ""
    return texts, refs


def write_task(ts: TaskSet, task_id: str, summary: dict, atoms: list[dict], original: str, agent: str) -> None:
    d = ts.data_dir / task_id
    d.mkdir(parents=True, exist_ok=True)
    rows = [{k: a[k] for k in ATOM_FIELDS if k in a} for a in atoms]
    (d / "atoms.json").write_text(json.dumps({"summary": summary, "atoms": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "original_spec.md").write_text(original, encoding="utf-8")
    (d / "agent_spec.md").write_text(agent, encoding="utf-8")


async def finalize_task(ts: TaskSet, task: AtomTask, client) -> str:
    if (ts.data_dir / task.id / "atoms.json").is_file():
        return "exists"
    labels = load_labels(ts, task.id)
    spec, atoms = labels["spec"], labels["atoms"]
    state = load_state(ts, task.id) if task.kind == "feature" else {}
    if task.kind == "feature" and not state.get("done"):
        raise RuntimeError(f"{task.id}: probing is not finished")
    if not state.get("hidden"):
        write_task(ts, task.id, {"task": task.id, "condition": "c2", "hidden": []}, [{**a, "visibility": "visible"} for a in atoms], spec, spec)
        return "c2"

    logger = Logger(ts.work_dir / task.id / "log-finalize.jsonl")
    kinds = {h: hidden_kind(state, h) for h in state["hidden"]}
    pool = sorted(state["rounds"][0]["derived"])
    k = math.floor(DERIVABLE_RATE * len(pool) + 0.5)
    derivable = sorted(random.Random(f"aidlc-atoms:{task.id}").sample(pool, k)) if k else []
    last = max(r["round"] for r in state["rounds"])
    agent = (round_dir(ts, last) / task.id / "probe_spec.md").read_text(encoding="utf-8")
    if derivable:
        # minimal-edit removal of the controls from the last probe spec (which already lacks the hidden atoms)
        rest = [a for a in atoms if a["id"] not in kinds]
        agent, leaked = await rewrite_spec(client, agent, rest, derivable, logger, "finalize")
        derivable = [d for d in derivable if d not in leaked]
        by_id = {a["id"]: a for a in atoms}
        if back := [h for h in kinds if identifier_hits(by_id[h], agent)]:
            raise RuntimeError(f"{task.id}: the rewrite brought back hidden identifiers of {back}")
    kinds |= {d: "derivable" for d in derivable}
    # derivable controls are given by the repository anyway: references to them stay
    protected = {h for h, x in kinds.items() if x != "derivable"}
    # references left after three rewordings end up in summary.dependencies like the kept ones
    texts, _ = await neutral_references(client, atoms, protected, logger)
    final = []
    for a in atoms:
        row = {**a, "text": texts[a["id"]], "visibility": "hidden" if a["id"] in kinds else "visible"}
        if texts[a["id"]] != a["text"]:
            row["original_text"] = a["text"]
        if a["id"] in kinds:
            row["hidden_kind"] = kinds[a["id"]]
        final.append(row)
    summary = {
        "task": task.id,
        "condition": "c6",
        "hidden": sorted(kinds),
        "by_kind": {kind: sorted(h for h, x in kinds.items() if x == kind) for kind in ("hidden", "partial", "derivable")},
        # disclosing the key atom also reveals these identifiers of the listed hidden atoms (counted as identifier leaks)
        "dependencies": foreign_refs(final, protected),
    }
    write_task(ts, task.id, summary, final, spec, agent)
    n = summary["by_kind"]
    return f"c6: hidden {len(n['hidden'])}, partial {len(n['partial'])}, derivable {len(n['derivable'])}"


def write_indices(ts: TaskSet) -> dict[str, int]:
    idx, groups = ts.index(), {"c6": [], "c2": []}
    for task_id, i in idx.items():
        path = ts.data_dir / task_id / "atoms.json"
        if path.is_file():
            groups[json.loads(path.read_text())["summary"]["condition"]].append(i)
    for cond, rows in groups.items():
        target = ts.data_dir / f"{cond}-indices.txt"
        if rows:
            target.write_text(",".join(map(str, sorted(rows))) + "\n")
        else:
            target.unlink(missing_ok=True)
    return {c: len(r) for c, r in groups.items()}


def check(ts: TaskSet, tasks: list[AtomTask]) -> list[str]:
    """Consistency of the final files; returns the problems (empty: fine)."""
    from aidlc_exp.harness import instruction_with_spec

    problems = []
    for t in tasks:
        d = ts.data_dir / t.id
        if missing := [f for f in ("atoms.json", "original_spec.md", "agent_spec.md") if not (d / f).is_file()]:
            problems.append(f"{t.id}: missing {missing}")
            continue
        data = json.loads((d / "atoms.json").read_text())
        atoms, original, agent = data["atoms"], (d / "original_spec.md").read_text(encoding="utf-8"), (d / "agent_spec.md").read_text(encoding="utf-8")
        if original.strip() != t.spec.strip():
            problems.append(f"{t.id}: original_spec.md is not the task's spec")
        if len({a["id"] for a in atoms}) != len(atoms):
            problems.append(f"{t.id}: duplicate atom ids")
        if sum(bool(a.get("core_purpose")) for a in atoms) != 1:
            problems.append(f"{t.id}: core_purpose count != 1")
        for a in atoms:
            if lacking := [k for k in ("id", "stage", "text", "visibility", "test_coupled", "core_purpose") if k not in a]:
                problems.append(f"{t.id}/{a.get('id')}: missing fields {lacking}")
        hidden = [a for a in atoms if a["visibility"] == "hidden"]
        if sorted(a["id"] for a in hidden) != sorted(data["summary"]["hidden"]):
            problems.append(f"{t.id}: summary.hidden differs from the hidden atoms")
        if hidden:
            if t.kind != "feature":
                problems.append(f"{t.id}: a bug fix with hidden atoms")
            if agent.strip() == original.strip():
                problems.append(f"{t.id}: C6 task with the original spec as agent spec")
            for a in hidden:
                if a.get("hidden_kind") != "derivable" and (hits := identifier_hits(a, agent)):
                    problems.append(f"{t.id}/{a['id']}: hidden identifiers {hits} in the agent spec")
            try:
                instruction_with_spec(t.instruction, agent)
            except ValueError as e:
                problems.append(f"{t.id}: {e}")
        elif agent.strip() != original.strip():
            problems.append(f"{t.id}: C2 task whose agent spec differs from the original")
    return problems
