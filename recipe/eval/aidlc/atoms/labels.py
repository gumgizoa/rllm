"""Stage 1 of the hidden-atom pipeline: split a task's spec into labelled atoms.

extract  (spec only)          atoms with a stage label, identifiers, own identifiers, one core-purpose atom
couple   (+ test patch)       test_coupled: a graded test depends on the atom's exact content, with evidence
infer    (spec only, features) inferable: the other atoms' own information forces this atom's content

Bug fixes (GitHub issues, no requirements or interface section) get the ISSUE_NOTE with extract and no infer step:
they keep every atom visible (C2). Output: <work dir>/<task id>/labels.json.
"""

from __future__ import annotations

import asyncio
import json

from aidlc_exp.atoms.llm import Logger, claude_json
from aidlc_exp.atoms.prompts import COUPLE_SCHEMA, COUPLE_SYSTEM, EXTRACT_SCHEMA, EXTRACT_SYSTEM, INFER_SCHEMA, INFER_SYSTEM, ISSUE_NOTE
from aidlc_exp.atoms.tasks import AtomTask, TaskSet


def atoms_for_prompt(atoms: list[dict], fields=("id", "stage", "text", "identifiers", "own_identifiers")) -> str:
    return json.dumps([{k: a[k] for k in fields if k in a} for a in atoms], ensure_ascii=False, indent=1)


def grep_hint(atoms: list[dict], test_patch: str) -> dict[str, list[str]]:
    """Which atom identifiers occur literally in the added lines of the test patch (a hint for couple)."""
    added = "\n".join(line for line in test_patch.splitlines() if line.startswith("+"))
    return {a["id"]: [i for i in a["identifiers"] if len(i) >= 3 and i in added] for a in atoms}


def is_candidate(a: dict) -> bool:
    """An atom the probe may hide: test-coupled, not the core purpose, not a harness instruction, not inferable."""
    return bool(a.get("test_coupled")) and not a.get("core_purpose") and a.get("stage") != "harness" and not a.get("inferable")


def load_labels(ts: TaskSet, task_id: str) -> dict:
    return json.loads((ts.work_dir / task_id / "labels.json").read_text())


async def label_task(ts: TaskSet, task: AtomTask, client, sem: asyncio.Semaphore) -> dict:
    out = ts.work_dir / task.id
    if (out / "labels.json").is_file():
        return load_labels(ts, task.id)
    async with sem:
        logger = Logger(out / "log-labels.jsonl")
        bugfix = task.kind == "bugfix"
        ext = await claude_json(client, EXTRACT_SYSTEM + (ISSUE_NOTE if bugfix else ""), f"<spec>\n{task.spec}\n</spec>", EXTRACT_SCHEMA, "extract", logger)
        atoms = ext["atoms"]
        ids = [a["id"] for a in atoms]
        if len(set(ids)) != len(ids):
            raise RuntimeError(f"{task.id}: duplicate atom ids {ids}")
        if sum(a["core_purpose"] for a in atoms) != 1:
            # keep the first core-purpose atom, or the first requirements atom
            cores = [a for a in atoms if a["core_purpose"]] or [a for a in atoms if a["stage"] == "requirements"] or atoms[:1]
            for a in atoms:
                a["core_purpose"] = a is cores[0]

        hint = grep_hint(atoms, task.test_patch)
        graded = (
            f"fail_to_pass: unknown (bug-fix task: the graded test files below must pass after the change)\ngraded test files: {json.dumps(task.test_files)}"
            if bugfix
            else f"fail_to_pass: {json.dumps(task.f2p)}\npass_to_pass: {json.dumps(task.p2p[:200])}"
        )
        couple_user = (
            f"<atoms>\n{atoms_for_prompt(atoms)}\n</atoms>\n\n"
            f"<graded_tests>\n{graded}\n</graded_tests>\n\n"
            f"<identifier_grep_hits>\n{json.dumps(hint, ensure_ascii=False)}\n</identifier_grep_hits>\n\n"
            f"<test_patch>\n{task.test_patch[:180000]}\n</test_patch>"
        )

        async def labels(system: str, user: str, schema: dict, step: str) -> dict[str, dict]:
            # the model occasionally drops an atom; ask again (up to three times) until every atom is labelled
            got_ids: dict[str, dict] = {}
            for attempt in range(3):
                got = await claude_json(client, system, user, schema, f"{step}{attempt or ''}", logger)
                got_ids = {x["id"]: x for x in got["labels"]}
                if all(i in got_ids for i in ids):
                    return got_ids
            raise RuntimeError(f"{task.id}: {step} left atoms unlabelled: {[i for i in ids if i not in got_ids]}")

        steps = [labels(COUPLE_SYSTEM, couple_user, COUPLE_SCHEMA, "couple")]
        if not bugfix:
            steps.append(labels(INFER_SYSTEM, f"<atoms>\n{atoms_for_prompt(atoms)}\n</atoms>", INFER_SCHEMA, "infer"))
        results = await asyncio.gather(*steps)
        cmap, imap = results[0], (results[1] if not bugfix else {})
        for a in atoms:
            a["test_coupled"] = bool(cmap[a["id"]]["test_coupled"]) and a["stage"] != "harness"
            a["coupling_evidence"] = cmap[a["id"]]["evidence"]
            if not bugfix:
                a["inferable"] = bool(imap[a["id"]]["inferable"])
                a["inferable_reason"] = imap[a["id"]]["reason"]
        data = {"task": task.id, "kind": task.kind, "spec": task.spec, "atoms": atoms, "candidates": [a["id"] for a in atoms if is_candidate(a)]}
        (out / "labels.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        return data
