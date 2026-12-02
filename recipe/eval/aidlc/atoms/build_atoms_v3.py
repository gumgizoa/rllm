#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.8", "openai>=1.60"]
# ///
"""Hidden atoms v3: hide only what an engineer cannot find out from the repository.

The atoms-v2 audit (docs/results.md 2.6) showed that most hidden atoms could be derived from the
repository, the ecosystem's conventions or the visible spec: atoms-v2 judged inferability from the
other atoms only, without the repository. v3 decides it empirically. A coding agent (Claude Sonnet 5.5,
openhands-sdk through rLLM, in the task's own container at the base commit, no network, no tests) gets
the spec without the candidate atoms and one question per candidate, explores the repository and
answers. An atom whose content it recovers exactly is derivable and stays visible; the rest are the
hidden atoms. Because restoring the derivable atoms adds information, the remaining ones are probed
again with that spec, until no further atom is recovered (a fixed point, at most MAX_ROUNDS rounds);
the hidden atoms are then underivable from the last probe spec, which becomes C6's agent spec.

Atoms, stage labels and test coupling come from atoms-v2 (``data/atoms-v2/<id>/atoms.json``). Candidates:
test-coupled, not the core purpose, not a harness instruction, not inferable from the other atoms.

Steps, per round r (output ``data/atoms-v3/<id>/``):

  prepare --round r   r = 1: one question per candidate (Claude Opus 5.5), the probe spec without all
                      candidates (minimal-edit rewrite, own-identifier leak check). r > 1: the probe spec
                      without the atoms still hidden after round r-1. Writes ``round<r>/instruction.md``.
  (probe)             run_condition.sh probe ... with AIDLC_PROBE_DIR=data/atoms-v3/round<r>, rollouts in
                      out/probe-runs/atoms-v3/<run>/probe-r<r>/
                      (see ``probe_cmd``); every rollout saves ``answers.json``.
  grade --round r     For every probe sample (SAMPLES rollouts per task and round), Claude Opus 5.5
                      compares each answer with its atom: exact / partial / none, and whether it rests
                      on memory of the upstream project (from_recall, recorded only) and whether the
                      evidence determines it (supported). An atom that any sample recovers exactly with
                      supporting evidence is derivable; an exact answer the evidence does not determine
                      (memory or luck) is not. Updates ``state.json``.
  finalize            the C6 atoms of every task with a hidden atom (tasks without one are excluded):
                      ``atoms.json`` (visibility, hidden_kind hidden / partial / derivable),
                      ``agent_spec.md``, ``original_spec.md`` next to ``state.json``. hidden and partial
                      atoms are the probe's; derivable is a control: DERIVABLE_RATE of the atoms-v2 hidden
                      atoms that round 1 recovered. No atom text keeps another hidden atom's own
                      identifiers (reworded to neutral references, checked for preserved content).
  status              per task: candidates, derivable, hidden, rounds.

Run (from the rllm repo root; A=recipe/eval/aidlc):

    set -a; . $A/.env; set +a
    (cd $A && nohup /workspace/rllm/.venv/bin/litellm --config config/litellm-claude.yaml \
        --host 127.0.0.1 --port 18100 > out/logs/litellm.log 2>&1 &)
    uv run --script $A/atoms/build_atoms_v3.py prepare --round 1      # prints the probe command for the round
    <probe command>                                             # 2 samples per task, e.g. concurrency 16
    uv run --script $A/atoms/build_atoms_v3.py grade --round 1
    ... prepare / probe / grade --round 2, 3, ... until status shows every task done
    uv run --script $A/atoms/build_atoms_v3.py finalize

Every step is resumable per task. The 2026-11-18 run is documented in docs/results.md 2.8.
"""

from __future__ import annotations

import argparse
import asyncio
import glob
import json
import math
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the benchmark root: aidlc_exp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling scripts

import anthropic  # noqa: E402
from aidlc_exp.common import ATOMS_DIR, DATA_DIR, OUT_DIR, SUBSET_IDS, load_env_file, read_ids  # noqa: E402
from build_atoms import COMMON_DEFS, COMMON_WORDS, REWRITE_SCHEMA, REWRITE_SYSTEM, Logger, atoms_for_prompt, claude_json  # noqa: E402

# Other datasets (build_atoms_384.py) point these at their own directories: AIDLC_ATOMS_V2_DIR (atoms-v2 output),
# AIDLC_ATOMS_V3_DIR (state, rounds, probe runs, final atoms), AIDLC_DATASET_INDEX (JSON {task id: rLLM task index}),
# AIDLC_DATASET / AIDLC_SPLIT (the rLLM dataset the probe runs on). Unset: the SWE-bench Pro V2 run of 2026-11-18.
ATOMS_DIR = Path(os.environ.get("AIDLC_ATOMS_V2_DIR") or ATOMS_DIR)
V3_DIR = Path(os.environ.get("AIDLC_ATOMS_V3_DIR") or DATA_DIR / "atoms-v3")
# probe rollouts (run_condition.sh with AIDLC_RUNS_ROOT): git-ignored, apart from the experiment runs in out/runs
PROBE_RUNS_DIR = Path(os.environ.get("AIDLC_PROBE_RUNS_DIR") or OUT_DIR / "probe-runs" / V3_DIR.name)
MAX_ROUNDS = 5
SAMPLES = 2  # probe rollouts per task and round; an atom any of them recovers is derivable
DERIVABLE_RATE = 0.3  # finalize: share of the atoms-v2 hidden atoms that round 1 found derivable, hidden as a control

QUESTION_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

Some atoms of the spec (the TARGET atoms) will be withheld from an engineer who implements the task.
We want to know whether the engineer can still find out each target atom's information without asking,
from the rest of the spec and the repository. For each target atom write ONE question that asks for
exactly the information of that atom, as the engineer would ask the product owner.

The engineer sees the question together with the PROBE SPEC (the spec without the target atoms, given
below). Rules:
- Do not give away the answer. The question must not contain the atom's own identifiers, exact strings,
  values, or the choice the atom makes (if the atom says the default is `[]`, do not ask "is the default
  empty?"; ask "what is the default value of ...?"). Words and identifiers that the probe spec itself
  contains may be used.
- Do not suggest answers or their shape: no candidate values, examples, yes/no framings or hints such as
  "(nil)", "should it be an array?", "can they be exempted through some group?". Ask open questions
  ("what ...", "which ...", "how ...") that a reader cannot answer from the question itself.
- Ask for the exact form the atom specifies, so that the answer can be checked: the exact name and
  signature, file location, exact message or string, value, precedence order, rule, return shape.
- Cover all of the atom's information: if the atom states several facts (a name and a signature and a
  location), the question asks for all of them.
- Refer to the thing the atom is about in neutral words the probe spec makes understandable (e.g. "the
  new controller that serves the advanced settings page" when the probe spec mentions that page).
- One question per target atom, self-contained, in English.
"""
)

QUESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "question": {"type": "string"}},
                "required": ["id", "question"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}

PROBE_INSTRUCTION = """\
You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
{spec}
</change_description>

<questions>
{questions}
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{{
  "answers": [
    {{
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }}
  ]
}}

Give one entry for every question id: {ids}.
"""

GRADE_SYSTEM = """\
You grade whether an engineer recovered withheld information.

A task spec was split into atoms. Some atoms were withheld from an engineer, who was asked one question
per withheld atom and answered it by exploring the repository. For each atom, compare the engineer's
answer with the atom (the withheld information, which is the ground truth the hidden tests check).

Verdicts:
- exact: the answer states the same content as the atom for everything the atom states. Identifiers,
  file paths, signatures, exact strings and values must match exactly (formatting such as quotes or a
  type written in another notation does not matter). Rules and behaviour must be equivalent: an
  implementation that follows the answer would satisfy the atom. Extra detail in the answer is fine
  unless it contradicts the atom.
- partial: some of the atom's facts are recovered exactly and others are missing, different or vague.
- none: the atom's information is not recovered, or the answer contradicts it.

Do not give credit for hedged answers that list several alternatives unless the answer clearly commits
to the right one. Judge only against the atom, not against what you think is best.

Also decide from_recall: true when the answer rests on the engineer's memory of the project's upstream code
or of this change rather than on the repository: its basis is "recall", or its evidence cites upstream code,
later versions or memory, or it states specifics (exact constant values, messages, names) that its evidence
does not trace to the repository, the description or a stated convention. A name or value that follows a
convention the evidence points to (a sibling feature, a naming pattern) is not recall.

Also decide supported: true when the answer's evidence determines this specific answer, so that another
engineer following the same evidence would arrive at the same content. Ignore the engineer's basis label
and any remark about memory or recall: judge only whether the cited evidence, or the obvious reasoning from
the description and the repository, leads to this answer. The evidence must be concrete: repository
code, files or tests it names, text of the description, or a convention with an example in the repository.
An exact name, string, message or value is supported only if the evidence shows the pattern it follows (for
example an existing sibling `groupsExemptFromPostQueue` for `groupsExemptFromMaintenanceMode`, or an
existing constant prefix); an arbitrary choice that merely turns out right is not supported. A rule or behaviour
is supported when the evidence (existing code, the description, the language or library) makes it the natural
implementation, or the only sensible one.

For each atom return the verdict, the facts of the atom that the answer recovered and the facts it did
not recover (each as short phrases; empty lists when not applicable), and a one-sentence reason.
"""

GRADE_SCHEMA = {
    "type": "object",
    "properties": {
        "grades": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["exact", "partial", "none"]},
                    "recovered": {"type": "array", "items": {"type": "string"}},
                    "missing": {"type": "array", "items": {"type": "string"}},
                    "from_recall": {"type": "boolean"},
                    "supported": {"type": "boolean"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "verdict", "recovered", "missing", "from_recall", "supported", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["grades"],
    "additionalProperties": False,
}


REFERENCE_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

The atoms below are given to a user-simulator, which discloses a HIDDEN atom only when the engineer asks
about it, quoting its text (identifiers and strings verbatim). Some atom texts contain the own
identifiers or exact strings of ANOTHER hidden atom, so disclosing one atom (or a visible atom) would
also reveal the other hidden atom without the engineer asking for it.

For every atom listed under <atoms_to_reword>, decide for each listed foreign identifier:
- reword: the identifier only REFERS to the other atom's thing (e.g. "raises `AnsibleRequiredOptionError`"
  in a rule about when to fail). Replace it with a neutral description that names the thing without
  giving it away ("raises the new exception class for missing required options").
- keep: the identifier is part of this atom's OWN content, so removing it would lose this atom's
  information: inside an exact string, message or value this atom specifies (an error message that quotes
  a config key), or this atom's own location, type or signature that happens to coincide with the other
  atom's (both are "available from `ansible.config.manager`"). Keep it verbatim and list it under kept.
Return the new text (unchanged if everything is kept) and the kept identifiers. Do not add information;
do not drop any of the atom's own facts.
"""
)

REFERENCE_SCHEMA = {
    "type": "object",
    "properties": {
        "rewrites": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "text": {"type": "string"}, "kept": {"type": "array", "items": {"type": "string"}}},
                "required": ["id", "text", "kept"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["rewrites"],
    "additionalProperties": False,
}

PRESERVE_SYSTEM = """\
For each item, compare the ORIGINAL atom text with the REWORDED one. The rewording was allowed to replace
the listed foreign identifiers with neutral descriptions and nothing else. Decide whether the reworded
text still states all the other information of the original (same identifiers, values, strings, rules).
"""

PRESERVE_SCHEMA = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "preserved": {"type": "boolean"}, "lost": {"type": "string"}},
                "required": ["id", "preserved", "lost"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["results"],
    "additionalProperties": False,
}


# ---------------------------------------------------------------------------- helpers


def v2_atoms(iid: str) -> tuple[str, list[dict]]:
    """Original spec and the atoms-v2 atoms with their original (un-reworded) texts."""
    d = ATOMS_DIR / iid
    atoms = json.loads((d / "atoms.json").read_text())["atoms"]
    out = []
    for a in atoms:
        a = {k: v for k, v in a.items() if k not in ("visibility", "selected_hidden", "leaked_in_agent_spec", "lost_in_rewrite")}
        if "original_text" in a:
            a["text"] = a.pop("original_text")
        out.append(a)
    return (d / "original_spec.md").read_text(), out


def is_candidate(a: dict) -> bool:
    return bool(a.get("test_coupled")) and not a.get("core_purpose") and not a.get("harness") and not a.get("inferable")


def identifier_hits(atom: dict, text: str) -> list[str]:
    return [i for i in atom.get("own_identifiers") or [] if len(i.strip()) >= 4 and i.strip().lower() not in COMMON_WORDS and i.strip() in text]


def load_state(iid: str) -> dict:
    path = V3_DIR / iid / "state.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def save_state(iid: str, state: dict) -> None:
    (V3_DIR / iid).mkdir(parents=True, exist_ok=True)
    (V3_DIR / iid / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def short(iid: str) -> str:
    return iid.removeprefix("instance_")[:51]


def dataset_index() -> dict[str, int]:
    """rLLM task index of every subset task (the dataset lists the task directories sorted by name)."""
    if os.environ.get("AIDLC_DATASET_INDEX"):
        return json.loads(Path(os.environ["AIDLC_DATASET_INDEX"]).read_text())
    ids = sorted(read_ids(str(SUBSET_IDS)))
    return {iid: i for i, iid in enumerate(ids)}


async def probe_spec(client, spec: str, atoms: list[dict], hidden: list[str], logger: Logger, step: str) -> tuple[str, list[str]]:
    """Minimal-edit rewrite of the spec without ``hidden``; returns the spec and the atoms that still leak."""
    hidden_atoms = [a for a in atoms if a["id"] in hidden]
    visible_atoms = [a for a in atoms if a["id"] not in hidden]
    feedback, leaking = "", []
    text = spec
    for attempt in range(3):
        rw = await claude_json(
            client,
            REWRITE_SYSTEM,
            f"<original_spec>\n{spec}\n</original_spec>\n\n<hidden_atoms>\n{atoms_for_prompt(hidden_atoms)}\n</hidden_atoms>\n\n"
            f"<visible_atoms>\n{atoms_for_prompt(visible_atoms)}\n</visible_atoms>{feedback}",
            REWRITE_SCHEMA,
            f"{step}-rewrite{attempt}",
            logger,
        )
        text = rw["agent_spec"].strip() + "\n"
        problems = [f"{a['id']}: the identifiers {hits} still appear in the agent spec" for a in hidden_atoms if (hits := identifier_hits(a, text))]
        leaking = [p.split(":", 1)[0] for p in problems]
        if not problems:
            break
        feedback = "\n\n<previous_attempt_problems>\n" + "\n".join(problems) + "\n</previous_attempt_problems>"
    return text, leaking


# ---------------------------------------------------------------------------- steps


async def prepare_one(iid: str, rnd: int, client) -> str:
    out = V3_DIR / iid
    rdir = V3_DIR / f"round{rnd}" / iid
    if (rdir / "instruction.md").is_file():
        return "exists"
    spec, atoms = v2_atoms(iid)
    state = load_state(iid)
    logger = Logger(out / f"log-round{rnd}-prepare.jsonl")
    if rnd == 1:
        candidates = [a["id"] for a in atoms if is_candidate(a)]
        # questions of an earlier preparation of the same candidates are kept (they were reviewed)
        kept = state.get("questions") if state.get("candidates") == candidates else None
        state = {"instance_id": iid, "candidates": candidates, "hidden": candidates, "rounds": [], "questions": kept or {}}
        if not candidates:
            save_state(iid, {**state, "done": True})
            return "no candidates"
    else:
        if state.get("done"):
            return "done"
        if not state.get("rounds") or state["rounds"][-1]["round"] != rnd - 1:
            raise RuntimeError(f"{iid}: round {rnd - 1} is not graded")
    hidden = state["hidden"]
    text, leaking = await probe_spec(client, spec, atoms, hidden, logger, f"round{rnd}")
    if leaking:
        # still in the spec after three rewrites: the engineer has it anyway
        hidden = [h for h in hidden if h not in leaking]
        state.setdefault("leaked_in_spec", []).extend(leaking)
        if not hidden:
            save_state(iid, {**state, "hidden": [], "done": True})
            return "done (the rest stays in the spec)"
    by_id = {a["id"]: a for a in atoms}
    questions = state.get("questions") or {}
    missing = [h for h in hidden if h not in questions]
    if missing:
        feedback = ""
        for attempt in range(3):
            got = await claude_json(
                client,
                QUESTION_SYSTEM,
                f"<probe_spec>\n{text}\n</probe_spec>\n\n<target_atoms>\n{atoms_for_prompt([by_id[h] for h in missing])}\n</target_atoms>{feedback}",
                QUESTION_SCHEMA,
                f"round{rnd}-questions{attempt}",
                logger,
            )
            new = {q["id"]: q["question"].strip() for q in got["questions"] if q["id"] in missing}
            problems = [f"{h}: missing question" for h in missing if h not in new]
            # identifiers the probe spec itself contains may be used (the prompt allows them)
            problems += [f"{h}: the question gives away {hits}" for h, q in new.items() if (hits := [i for i in identifier_hits(by_id[h], q) if i not in text])]
            if not problems:
                break
            feedback = "\n\n<previous_attempt_problems>\n" + "\n".join(problems) + "\n</previous_attempt_problems>"
        if problems:
            raise RuntimeError(f"{iid}: questions still failing: {problems}")
        questions.update(new)
    state["questions"] = questions
    state["hidden"] = hidden
    qtext = "\n\n".join(f"[{h}] {questions[h]}" for h in hidden)
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "probe_spec.md").write_text(text, encoding="utf-8")
    (rdir / "instruction.md").write_text(PROBE_INSTRUCTION.format(spec=text.strip(), questions=qtext, ids=", ".join(hidden)), encoding="utf-8")
    save_state(iid, state)
    return f"{len(hidden)} questions"


def find_answers(run: str, rnd: int, iid: str) -> list[Path]:
    """Every probe sample of this task and round: one answers.json per rollout directory."""
    return [Path(p) for p in sorted(glob.glob(str(PROBE_RUNS_DIR / run / f"probe-r{rnd}" / iid / "attempt*" / "answers.json")))]


async def grade_sample(iid: str, rnd: int, k: int, path: Path, hidden: list[str], state: dict, by_id: dict, client) -> dict:
    try:
        answers = {x["question_id"]: x for x in json.loads(path.read_text())["answers"]}
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise RuntimeError(f"{iid}: unreadable answers {path}: {e}") from e
    fields = {"answer": "(no answer)", "basis": "", "evidence": ""}
    items = [{"id": h, "atom": by_id[h]["text"], "question": state["questions"][h], **{f: (answers.get(h) or {}).get(f, d) for f, d in fields.items()}} for h in hidden]
    logger = Logger(V3_DIR / iid / f"log-round{rnd}-grade{k}.jsonl")
    got = await claude_json(client, GRADE_SYSTEM, json.dumps(items, ensure_ascii=False, indent=1), GRADE_SCHEMA, f"round{rnd}-grade{k}", logger)
    grades = {g["id"]: g for g in got["grades"] if g["id"] in hidden}
    if set(grades) != set(hidden):
        raise RuntimeError(f"{iid}: grades missing for {sorted(set(hidden) - set(grades))}")
    for h in hidden:
        a = answers.get(h) or {}
        # derivable: recovered exactly, and the evidence determines it. Whether the engineer also remembered it
        # (from_recall, basis "recall") does not matter: what counts is that the repository settles it.
        grades[h]["derivable"] = grades[h]["verdict"] == "exact" and grades[h]["supported"]
        grades[h]["answer"] = a
    return {"file": str(path), "grades": grades}


async def grade_one(iid: str, rnd: int, run: str, client, min_samples: int) -> str:
    state = load_state(iid)
    if state.get("done") or not state.get("hidden"):
        return "done"
    if any(r["round"] == rnd for r in state["rounds"]):
        return "graded"
    paths = find_answers(run, rnd, iid)
    if len(paths) < min_samples:
        return f"{len(paths)}/{min_samples} samples"
    _, atoms = v2_atoms(iid)
    by_id = {a["id"]: a for a in atoms}
    hidden = state["hidden"]
    samples = await asyncio.gather(*(grade_sample(iid, rnd, k, p, hidden, state, by_id, client) for k, p in enumerate(paths)))
    # an atom is derivable when any sample recovers it: the question is whether an engineer can find it out
    derived = [h for h in hidden if any(smp["grades"][h]["derivable"] for smp in samples)]
    state["rounds"].append({"round": rnd, "probed": hidden, "derived": derived, "samples": samples})
    state["hidden"] = [h for h in hidden if h not in derived]
    state["done"] = not derived or not state["hidden"] or rnd >= MAX_ROUNDS
    save_state(iid, state)
    return f"derived {len(derived)}/{len(hidden)} ({len(samples)} samples)"


def hidden_kind(state: dict, h: str) -> str:
    """hidden: no probe sample recovered it with evidence; partial: the best sample recovered part of it."""
    last = [r for r in state["rounds"] if h in r["probed"]][-1]
    return "partial" if any(smp["grades"][h]["verdict"] == "partial" for smp in last["samples"]) else "hidden"


def foreign_refs(atoms: list[dict], hidden: set[str]) -> dict[str, dict[str, list[str]]]:
    """atom id -> {hidden atom id: its own identifiers that this atom's text contains}."""
    out: dict[str, dict[str, list[str]]] = {}
    for a in atoms:
        for h in hidden - {a["id"]}:
            hb = next(x for x in atoms if x["id"] == h)
            if hits := identifier_hits(hb, a["text"]):
                out.setdefault(a["id"], {})[h] = hits
    return out


async def finalize_one(iid: str, client) -> str:
    """C6 atoms for one task: hidden (and partial) atoms of the probe, plus a derivable control share."""
    state = load_state(iid)
    out = V3_DIR / iid
    if not state.get("done"):
        raise RuntimeError(f"{iid}: probing is not finished")
    if not state["hidden"]:
        return "excluded (no hidden atom)"
    if (out / "atoms.json").is_file():
        return "exists"
    spec, atoms = v2_atoms(iid)
    v2 = {a["id"]: a for a in json.loads((ATOMS_DIR / iid / "atoms.json").read_text())["atoms"]}
    logger = Logger(out / "log-finalize.jsonl")
    kinds = {h: hidden_kind(state, h) for h in state["hidden"]}
    # derivable control: atoms-v2 hidden atoms that round 1 recovered with all candidates removed, so they
    # stay derivable whatever else is hidden; the probes need no re-run
    pool = sorted(h for h in state["rounds"][0]["derived"] if v2.get(h, {}).get("selected_hidden"))
    k = math.floor(DERIVABLE_RATE * len(pool) + 0.5)
    derivable = sorted(random.Random(f"atoms-v3:{iid}").sample(pool, k)) if k else []
    last = max(r["round"] for r in state["rounds"])
    final_spec = (V3_DIR / f"round{last}" / iid / "probe_spec.md").read_text()
    leaked: list[str] = []
    if derivable:
        # minimal-edit removal of the derivable atoms from the last probe spec (which already lacks the hidden ones)
        rest = [a for a in atoms if a["id"] not in state["hidden"]]
        final_spec, leaked = await probe_spec(client, final_spec, rest, derivable, logger, "finalize")
        derivable = [d for d in derivable if d not in leaked]
        by = {a["id"]: a for a in atoms}
        back = [h for h in state["hidden"] if identifier_hits(by[h], final_spec)]
        if back:
            raise RuntimeError(f"{iid}: the rewrite brought back hidden identifiers of {back}")
    for d in derivable:
        kinds[d] = "derivable"
    hidden = set(kinds)
    # neutral references: no atom text may carry the own identifiers of another hidden or partial atom, except
    # where they are part of the atom's own content (kept, recorded as a dependency). Derivable atoms are a
    # control whose content the repository gives anyway; references to them stay.
    protected = {h for h, x in kinds.items() if x != "derivable"}
    texts = {a["id"]: a["text"] for a in atoms}
    kept: dict[str, set[str]] = {}

    def open_refs(trial: list[dict]) -> dict[str, dict[str, list[str]]]:
        out = {}
        for i, r in foreign_refs(trial, protected).items():
            r = {h: [x for x in ids if x not in kept.get(i, set())] for h, ids in r.items()}
            r = {h: ids for h, ids in r.items() if ids}
            if r:
                out[i] = r
        return out

    refs = open_refs(atoms)
    feedback = ""
    for attempt in range(3):
        if not refs:
            break
        todo = [{"id": i, "text": texts[i], "foreign_hidden": [{"atom": h, "identifiers": ids} for h, ids in r.items()]} for i, r in refs.items()]
        got = await claude_json(
            client,
            REFERENCE_SYSTEM,
            f"<atoms_to_reword>\n{json.dumps(todo, ensure_ascii=False, indent=1)}\n</atoms_to_reword>{feedback}",
            REFERENCE_SCHEMA,
            f"references{attempt}",
            logger,
        )
        new = {x["id"]: x["text"].strip() for x in got["rewrites"] if x["id"] in refs}
        for x in got["rewrites"]:
            if x["id"] in refs:
                allowed = {i for ids in refs[x["id"]].values() for i in ids}
                kept.setdefault(x["id"], set()).update(k for k in x["kept"] if k in allowed)
        items = [{"id": i, "original": texts[i], "reworded": new[i], "replaced": sorted({x for ids in refs[i].values() for x in ids})} for i in new]
        pres = await claude_json(client, PRESERVE_SYSTEM, json.dumps(items, ensure_ascii=False, indent=1), PRESERVE_SCHEMA, f"preserve{attempt}", logger)
        ok = {r["id"] for r in pres["results"] if r["preserved"]}
        lost = {r["id"]: r["lost"] for r in pres["results"] if not r["preserved"]}
        for i in ok:
            texts[i] = new[i]
        trial = [{**a, "text": texts[a["id"]]} for a in atoms]
        refs = open_refs(trial)
        problems = [f"{i}: still contains {r}" for i, r in refs.items()] + [f"{i}: lost its own information: {m}" for i, m in lost.items()]
        feedback = "\n\n<previous_attempt_problems>\n" + "\n".join(problems) + "\n</previous_attempt_problems>" if problems else ""
    final_atoms = []
    for a in atoms:
        row = {**{k: v for k, v in a.items() if k != "text"}, "text": texts[a["id"]]}
        if texts[a["id"]] != a["text"]:
            row["original_text"] = a["text"]
        row["visibility"] = "hidden" if a["id"] in hidden else "visible"
        row["selected_hidden"] = a["id"] in hidden
        if a["id"] in hidden:
            row["hidden_kind"] = kinds[a["id"]]
        final_atoms.append(row)
    summary = {
        "instance_id": iid,
        "pipeline_version": "atoms-v3",
        "hidden": sorted(hidden),
        "by_kind": {kind: sorted(h for h, x in kinds.items() if x == kind) for kind in ("hidden", "partial", "derivable")},
        "derivable_pool": pool,
        "derivable_leaked_in_spec": leaked,
        "unresolved_references": refs,
        # disclosing the key atom also reveals these identifiers of the listed hidden atoms (counted as identifier leaks)
        "dependencies": {i: {h: ids for h, ids in r.items()} for i, r in foreign_refs([{**a, "text": texts[a["id"]]} for a in atoms], protected).items()},
        "rounds": last,
    }
    (out / "original_spec.md").write_text(spec, encoding="utf-8")
    (out / "agent_spec.md").write_text(final_spec, encoding="utf-8")
    (out / "atoms.json").write_text(json.dumps({"summary": summary, "atoms": final_atoms}, ensure_ascii=False, indent=1), encoding="utf-8")
    n = summary["by_kind"]
    return f"hidden {len(n['hidden'])}, partial {len(n['partial'])}, derivable {len(n['derivable'])}, unresolved refs {len(refs)}"


def probe_cmd(rnd: int, run: str, iids: list[str], conc: int) -> str:
    idx = dataset_index()
    indices = ",".join(str(idx[i]) for i in sorted(iids, key=idx.get))
    dataset = "".join(f"{k}={os.environ[k]} " for k in ("AIDLC_DATASET", "AIDLC_SPLIT") if os.environ.get(k))
    if dataset:
        # restored task images (no build cache) are used as they are
        dataset += "RLLM_SKIP_BUILD_IF_EXISTS=1 "
    return (
        f"{dataset}AIDLC_CONFIG=$A/config/atom-probe.yaml AIDLC_SAMPLING=$A/config/sampling-claude.yaml "
        f"AIDLC_BASE_URL=http://127.0.0.1:18100/v1 AIDLC_MODEL=openai/claude-sonnet-5-5 "
        f"AIDLC_PROBE_DIR={V3_DIR}/round{rnd} AIDLC_LABEL=probe-r{rnd} "
        f"AIDLC_ATTEMPTS={SAMPLES} AIDLC_RUNS_ROOT={PROBE_RUNS_DIR} $A/scripts/run_condition.sh probe {conc} {run} --task-indices {indices}"
    )


def status() -> None:
    rows = []
    for path in sorted(V3_DIR.glob("*/state.json")):
        s = json.loads(path.read_text())
        derived = [d for r in s.get("rounds", []) for d in r["derived"]]
        rows.append((s["instance_id"], len(s.get("candidates", [])), len(derived), len(s.get("hidden", [])), len(s.get("rounds", [])), s.get("done", False)))
    print("instance | candidates | derivable | hidden | rounds | done")
    for r in rows:
        print(f"{short(r[0])} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]}")
    if rows:
        print(f"total: candidates {sum(r[1] for r in rows)}, derivable {sum(r[2] for r in rows)}, hidden {sum(r[3] for r in rows)}, tasks with 0 hidden {sum(r[3] == 0 for r in rows)}")


async def main_async(a) -> None:
    ids = read_ids(a.ids)
    if a.only:
        wanted = set(a.only.split(","))
        ids = [i for i in ids if i in wanted or any(i.startswith(w) or w in i for w in wanted)]
    client = anthropic.AsyncAnthropic(max_retries=4, timeout=1200.0)
    sem = asyncio.Semaphore(a.concurrency)

    async def one(iid):
        async with sem:
            if a.cmd == "prepare":
                return await prepare_one(iid, a.round, client)
            if a.cmd == "finalize":
                return await finalize_one(iid, client)
            return await grade_one(iid, a.round, a.run, client, a.samples)

    results = await asyncio.gather(*(one(i) for i in ids), return_exceptions=True)
    for iid, r in zip(ids, results, strict=True):
        print(f"{short(iid)}: {type(r).__name__ + ': ' + str(r) if isinstance(r, BaseException) else r}", flush=True)
    if a.cmd == "prepare":
        todo = [i for i, r in zip(ids, results, strict=True) if isinstance(r, str) and ("questions" in r or r == "exists") and not load_state(i).get("done")]
        if todo:
            print("\nprobe (from the rllm repo root, A=recipe/eval/aidlc, LiteLLM on :18100):")
            print(probe_cmd(a.round, a.run, todo, min(a.concurrency, len(todo))))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("cmd", choices=["prepare", "grade", "finalize", "status"])
    p.add_argument("--round", type=int, default=1)
    p.add_argument("--run", default="probe", help="run name of the probe rollouts (out/probe-runs/atoms-v3/<run>/probe-r<round>/)")
    p.add_argument("--ids", default=str(SUBSET_IDS))
    p.add_argument("--only", help="comma-separated instance ids or prefixes")
    p.add_argument("--concurrency", type=int, default=8)
    p.add_argument("--samples", type=int, default=SAMPLES, help="probe samples per task and round needed before grading")
    a = p.parse_args()
    if a.cmd == "status":
        status()
        return
    load_env_file()
    asyncio.run(main_async(a))


if __name__ == "__main__":
    main()
