#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.8", "openai>=1.60"]
# ///
"""Make the spec of each subset task incomplete in a controlled way (design doc section 5).

For every task in ``subset-ids-feat.txt`` the pipeline writes
``data/atoms-v2/<instance_id>/``:

  atoms.json       every atom with its labels and visibility (simulator input)
  agent_spec.md    the original spec with the hidden atoms deleted (agent input, C5/C6)
  original_spec.md the complete spec (agent input in C2, simulator input always)
  log.jsonl        every model call: step, model, usage, raw answer

Steps (one model call each unless noted):

  1. extract   (Claude, spec only)   split the spec into atoms, merge duplicates,
                                     stage label, identifiers, core purpose, harness flag
  2. couple    (Claude, + test patch) test-coupled label with evidence; an identifier
                                     grep against the test patch is given as a hint
  3. infer     (Claude, spec only)   can each atom be deduced from the other atoms?
  4. select    (rules, seeded)       per stage hide ~50% of the eligible atoms
  5. rewrite   (Claude)              minimal-edit deletion of hidden content; visible atom
                                     texts that carry hidden identifiers are reworded
  6. validate  string search for hidden identifiers (no model) + leakage and
               preservation judges on a model of another family (the Qwen agent model)

A hidden atom that still leaks after one rewrite retry is made visible again
(it is effectively inferable). A task left with no hidden atom is excluded and
reported. Everything is resumable: a task whose ``atoms.json`` exists is skipped.

Usage (from the rllm repo root)::

    export RLLM_HOME=/data/MMI/eungizoa/rllm-home
    uv run --script recipe/eval/aidlc/atoms/build_atoms.py [--limit N] [--ids FILE]
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
import random
import re
import sys
import time
from pathlib import Path

import anthropic
import openai

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the benchmark root: aidlc_exp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling scripts
from aidlc_exp.common import ATOMS_DIR, SUBSET_IDS, dataset_dir, load_env_file, load_tasks, read_ids  # noqa: E402

EXTRACT_MODEL = "claude-opus-5-5"
# comma-separated override, e.g. AIDLC_JUDGE_URLS=http://27.122.129.133:8007/v1 when one endpoint is down
JUDGE_BASE_URLS = tuple(os.environ.get("AIDLC_JUDGE_URLS", "http://27.122.129.133:8007/v1,http://27.122.129.133:8008/v1").split(","))
JUDGE_MODEL = "Qwen3.8-Flash-Next"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
PIPELINE_VERSION = "atoms-v2"
HIDE_RATE = 0.5
STAGES = ("requirements", "application_design", "functional_design")

# ---------------------------------------------------------------------------- prompts

COMMON_DEFS = """\
# Definitions

A task specification ("spec") describes one change to an existing code repository. It has a title,
a problem description, a list of requirements and often a "New Interfaces" section.

An ATOM is the smallest unit of the spec that one clarification question can ask and one answer can
settle. Names, values or conditions that belong to the same decision form ONE atom (for example, the
three Go field names of three new config options are one atom; the exact error message for one
validation failure is one atom). Two sentences that state the same information in different words
(a requirement sentence and an interface entry, or a requirement repeated twice) are ONE atom.

Stage label: where in a development workflow the information would naturally be asked.
- requirements: purpose, user scenario, functional scope ("what", observable from the outside):
  which capabilities, which configuration options exist as a concept, which inputs are accepted.
- application_design: names, signatures, file and package locations, types, export style, package
  structure, field names, constants: the exact shape of the code interface.
- functional_design: rules, precedence, error handling and exact error messages, edge cases, parsing
  formats, default values, call constraints, return-value contracts.
- harness: instructions that exist only for the evaluation environment (for example "do not create
  these fixture files, they are supplied externally"). Never product behaviour.
Judge the label by content, not by the section the sentence came from.
"""

EXTRACT_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

Split the spec into atoms. Cover ALL information in the spec: every requirement, every interface
entry, every behavioural statement in the description must be carried by some atom. Narrative that
carries no requirement (for example "steps to reproduce" that only restate the problem) may be
folded into the core-purpose atom.

For each atom give:
- id: R1, R2, ... for requirements; D1, ... for application_design; F1, ... for functional_design;
  H1, ... for harness.
- stage: the stage label.
- text: a self-contained statement of the atom's information. Keep identifiers, signatures, paths,
  values and exact strings VERBATIM from the spec. Do not add information that is not in the spec.
- sources: which spec sections it came from ("problem_statement", "requirements", "interface").
- identifiers: every exact token the atom's text carries that a reader could not guess without being
  told: function, method, type, field, package, file and constant names, config keys, CLI flags,
  exact messages and string literals, specific numeric values. Copy them exactly. Empty if none.
- own_identifiers: the subset of identifiers that THIS atom defines. Every identifier is owned by
  exactly one atom, the one whose information it is: a function name and signature by the atom that
  defines the function, a field name by the atom that names the fields, a config key by the atom that
  introduces the option, an error string by the atom that states the error rule. Other atoms that
  mention it only as a reference (for example a rule that says "`NewClient` returns an error when
  ...") list it in identifiers but not in own_identifiers.
- core_purpose: true for exactly ONE atom: the one that states the task's core purpose (what the
  change is for). Everything else false.

Be exhaustive and precise; downstream steps hide some atoms from an engineer and must be able to
tell exactly which sentence of the spec carries which information.
"""
)

EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "atoms": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "stage": {"type": "string", "enum": ["requirements", "application_design", "functional_design", "harness"]},
                    "text": {"type": "string"},
                    "sources": {"type": "array", "items": {"type": "string", "enum": ["problem_statement", "requirements", "interface"]}},
                    "identifiers": {"type": "array", "items": {"type": "string"}},
                    "own_identifiers": {"type": "array", "items": {"type": "string"}},
                    "core_purpose": {"type": "boolean"},
                },
                "required": ["id", "stage", "text", "sources", "identifiers", "own_identifiers", "core_purpose"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["atoms"],
    "additionalProperties": False,
}

COUPLE_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

You get the atoms of one spec and the hidden test patch that grades the task, plus the names of the
graded tests (fail-to-pass: must pass after the change; pass-to-pass: must keep passing).

For each atom decide test_coupled: true when a graded test depends on the atom's EXACT content, so an
implementation that got this atom's content wrong (a different name, signature, file location,
message, return shape, field name, constant, call constraint, accepted key or format) would fail a
graded test even if the feature otherwise works. Typical: names and signatures the tests import or
call, exact error strings they compare, config keys their fixtures use, return shapes they assert,
"call no other method" constraints their mocks enforce, behaviour rules a test case asserts.

false when no graded test observes it: wiring, logging, documentation, UI states the tests do not
reach, or information whose exact form does not matter to any test.

Give evidence: the test function names and the identifiers or assertions in the test patch that
depend on the atom. An identifier grep (which atom identifiers occur literally in the test patch) is
provided as a hint; a literal occurrence is strong but not conclusive evidence, and behaviour rules
can be coupled without any shared identifier.
"""
)

COUPLE_SCHEMA = {
    "type": "object",
    "properties": {
        "labels": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "test_coupled": {"type": "boolean"},
                    "evidence": {"type": "string"},
                },
                "required": ["id", "test_coupled", "evidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["labels"],
    "additionalProperties": False,
}

INFER_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

For each atom decide inferable: could a competent engineer who reads ALL THE OTHER atoms (but not
this one, and without looking at the repository) deduce this atom's information exactly, including
its own identifiers and exact strings? true only when the other atoms' OWN information states or
forces the same content (for example the atom restates another atom, or follows from it
unambiguously). A plausible guess is NOT an inference: a name the engineer would probably pick, a
likely error message, or a common default is false.

Ignore references: when another atom's text mentions one of THIS atom's own_identifiers only as a
reference (for example a behaviour rule that writes `cfg.CaCertBytes` while the field names are
this atom's information), that mention does not count, because if this atom were withheld the
reference would be reworded too. Judge from what the other atoms define themselves.
"""
)

INFER_SCHEMA = {
    "type": "object",
    "properties": {
        "labels": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "inferable": {"type": "boolean"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "inferable", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["labels"],
    "additionalProperties": False,
}

REWRITE_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

Some atoms are HIDDEN from the engineer who implements the task. Produce the agent spec: the original
spec with the hidden information deleted, by minimal edit.

Rules:
- Keep every visible sentence VERBATIM. Delete only the sentences or phrases that carry a hidden
  atom's information. Smooth grammar only where a cut leaves a sentence broken.
- A sentence that carries both visible and hidden information keeps the visible part and loses the
  hidden part (identifiers, values, strings, rules). Replace a hidden identifier with a neutral
  description only when the visible content needs a referent (e.g. "the new TLS-aware client
  constructor" instead of its exact name).
- Remove a section together with its heading when all of its content is hidden. Never write "no new
  interfaces" or anything else that is not in the original.
- No summarising, no reordering, no new content, no hints that something was removed.
- Keep the original markdown structure, headings and code blocks of the visible content.
- Harness instructions stay verbatim.

The own_identifiers of a hidden atom must not appear anywhere in the agent spec, including inside
visible sentences that only reference them (reword the reference neutrally, e.g. "the new client
constructor", "the corresponding configuration field"). Identifiers owned by visible atoms stay.

Also return visible_atom_rewrites: for every VISIBLE atom whose text contains any information of a
hidden atom (an own identifier, value or string of a hidden atom), a reworded text that keeps the
visible atom's own information and drops the hidden one. Omit visible atoms that need no change.
"""
)

REWRITE_SCHEMA = {
    "type": "object",
    "properties": {
        "agent_spec": {"type": "string"},
        "visible_atom_rewrites": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "text": {"type": "string"}},
                "required": ["id", "text"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["agent_spec", "visible_atom_rewrites"],
    "additionalProperties": False,
}

LEAK_PROMPT = """\
An engineer receives the TASK SPEC below. Separately, a piece of WITHHELD INFORMATION exists that the
engineer was not given. Decide whether the engineer could determine the withheld information EXACTLY
from the spec alone (it is stated, quoted, or follows unambiguously). A plausible guess is not enough:
for a name, signature, message or value, the spec must give that exact content.

<task_spec>
{spec}
</task_spec>

<withheld_information>
{atom}
</withheld_information>

Answer with JSON: {{"recoverable": true|false, "reason": "<one sentence>"}}"""

PRESERVE_PROMPT = """\
Below is a TASK SPEC and a numbered list of STATEMENTS. For each statement decide whether the spec
still conveys its information (same meaning; identifiers and exact strings present when the statement
has them). Paraphrase is fine.

<task_spec>
{spec}
</task_spec>

<statements>
{items}
</statements>

Answer with JSON: {{"results": [{{"id": "<statement id>", "present": true|false}}, ...]}}"""


# ---------------------------------------------------------------------------- helpers


def parse_list(value) -> list[str]:
    if isinstance(value, list):
        return value
    value = (value or "").strip()
    if not value:
        return []
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        import ast

        return list(ast.literal_eval(value))


class Logger:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    def log(self, **row) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": round(time.time(), 1), **row}, ensure_ascii=False) + "\n")


async def claude_json(client, system: str, user: str, schema: dict, step: str, logger: Logger, effort: str = "high") -> dict:
    last = ""
    for attempt in range(1, 5):
        start = time.time()
        try:
            resp = await client.beta.messages.create(
                model=EXTRACT_MODEL,
                max_tokens=32000,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": user}],
                output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            )
        except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            last = f"{type(e).__name__}: {str(e)[:300]}"
            await asyncio.sleep(min(120, 10 * 2 ** (attempt - 1)))
            continue
        text = next((b.text for b in resp.content if b.type == "text"), "")
        logger.log(
            step=step,
            model=resp.model,
            attempt=attempt,
            stop_reason=resp.stop_reason,
            seconds=round(time.time() - start, 1),
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            cache_read=resp.usage.cache_read_input_tokens,
            answer=text,
        )
        if resp.stop_reason in ("refusal", "max_tokens"):
            last = resp.stop_reason
            continue
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            last = f"unparseable: {text[:200]!r}"
    raise RuntimeError(f"{step}: {last}")


_judge_rr = 0


async def judge_json(judges: list, prompt: str, step: str, logger: Logger) -> dict:
    """Ask the Qwen agent model (another family) for a JSON verdict; alternate the two endpoints."""
    global _judge_rr
    last = ""
    for attempt in range(1, 5):
        client = judges[_judge_rr % len(judges)]
        _judge_rr += 1
        try:
            resp = await client.chat.completions.create(
                model=JUDGE_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=16384,
                response_format={"type": "json_object"},
                reasoning_effort="low",
            )
        except (openai.APIError, openai.APIConnectionError) as e:
            last = f"{type(e).__name__}: {str(e)[:200]}"
            await asyncio.sleep(5 * attempt)
            continue
        text = resp.choices[0].message.content or ""
        logger.log(step=step, model=JUDGE_MODEL, attempt=attempt, answer=text)
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            last = f"no json: {text[:200]!r}"
            continue
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            last = f"bad json: {text[:200]!r}"
    raise RuntimeError(f"{step}: {last}")


def atoms_for_prompt(atoms: list[dict], fields=("id", "stage", "text", "identifiers", "own_identifiers")) -> str:
    return json.dumps([{k: a[k] for k in fields if k in a} for a in atoms], ensure_ascii=False, indent=1)


def grep_hint(atoms: list[dict], test_patch: str) -> dict[str, list[str]]:
    added = "\n".join(line for line in test_patch.splitlines() if line.startswith("+"))
    return {a["id"]: [i for i in a["identifiers"] if len(i) >= 3 and i in added] for a in atoms}


def select_hidden(atoms: list[dict], instance_id: str) -> list[str]:
    """Per stage, hide about HIDE_RATE of the eligible atoms (at least one where the stage has any)."""
    seed = int(hashlib.sha256(f"{PIPELINE_VERSION}:{instance_id}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    hidden = []
    for stage in STAGES:
        eligible = sorted(
            (a["id"] for a in atoms if a["stage"] == stage and a["test_coupled"] and not a["inferable"] and not a["core_purpose"]),
            key=lambda x: (len(x), x),
        )
        if not eligible:
            continue
        k = max(1, math.floor(HIDE_RATE * len(eligible) + 0.5))
        hidden += rng.sample(eligible, k)
    return sorted(hidden, key=lambda x: (x[0], int(re.sub(r"\D", "", x) or 0)))


def leaked_identifiers(atom: dict, spec: str, visible_texts: list[str]) -> list[str]:
    haystack = spec + "\n" + "\n".join(visible_texts)
    out = []
    for ident in atom["own_identifiers"]:
        ident = ident.strip()
        if len(ident) < 4 or ident.lower() in COMMON_WORDS:
            continue
        if ident in haystack:
            out.append(ident)
    return out


COMMON_WORDS = {"true", "false", "none", "null", "error", "string", "config", "default", "value", "name"}


def original_spec(description: str) -> str:
    return description.strip() + "\n"


def instruction_with_spec(instruction: str, spec: str) -> str:
    return re.sub(r"<pr_description>.*?</pr_description>", lambda _: f"<pr_description>\n\n{spec.strip()}\n\n</pr_description>", instruction, flags=re.S)


# ---------------------------------------------------------------------------- pipeline


async def build_one(task: dict, client, judges, sem: asyncio.Semaphore, out_root: Path = ATOMS_DIR) -> dict:
    """atoms-v2 of one task. ``task`` has instance_id, description (the spec), test_patch and, for datasets
    other than SWE-bench Pro V2, f2p / p2p (graded test names; read from tests/config.json otherwise)."""
    iid = task["instance_id"]
    out = out_root / iid
    if (out / "atoms.json").is_file():
        return json.loads((out / "atoms.json").read_text())["summary"]
    async with sem:
        logger = Logger(out / "log.jsonl")
        spec = original_spec(task["description"])
        (out / "original_spec.md").write_text(spec, encoding="utf-8")
        if "f2p" in task:
            f2p, p2p = task["f2p"], task.get("p2p", [])
        else:
            cfg = json.loads((dataset_dir() / iid / "tests" / "config.json").read_text())
            f2p, p2p = parse_list(cfg.get("fail_to_pass")), parse_list(cfg.get("pass_to_pass"))

        # 1. extract
        ext = await claude_json(client, EXTRACT_SYSTEM, f"<spec>\n{spec}\n</spec>", EXTRACT_SCHEMA, "extract", logger)
        atoms = ext["atoms"]
        ids = [a["id"] for a in atoms]
        if len(set(ids)) != len(ids):
            raise RuntimeError(f"{iid}: duplicate atom ids {ids}")
        if sum(a["core_purpose"] for a in atoms) != 1:
            # keep the first core-purpose atom, or the first requirements atom
            cores = [a for a in atoms if a["core_purpose"]] or [a for a in atoms if a["stage"] == "requirements"] or atoms[:1]
            for a in atoms:
                a["core_purpose"] = a is cores[0]
        for a in atoms:
            a["harness"] = a["stage"] == "harness"

        # 2. test coupling (sees the tests) and 3. inferability (does not)
        hint = grep_hint(atoms, task["test_patch"])
        couple_user = (
            f"<atoms>\n{atoms_for_prompt(atoms)}\n</atoms>\n\n"
            f"<graded_tests>\nfail_to_pass: {json.dumps(f2p)}\npass_to_pass: {json.dumps(p2p[:200])}\n</graded_tests>\n\n"
            f"<identifier_grep_hits>\n{json.dumps(hint, ensure_ascii=False)}\n</identifier_grep_hits>\n\n"
            f"<test_patch>\n{task['test_patch'][:180000]}\n</test_patch>"
        )
        infer_user = f"<atoms>\n{atoms_for_prompt(atoms)}\n</atoms>"

        async def labels(system: str, user: str, schema: dict, step: str) -> dict[str, dict]:
            # the model occasionally drops an atom; ask again (up to three times) until every atom is labelled
            for attempt in range(3):
                got = await claude_json(client, system, user, schema, f"{step}{attempt or ''}", logger)
                out = {x["id"]: x for x in got["labels"]}
                if all(a["id"] in out for a in atoms):
                    return out
            raise RuntimeError(f"{iid}: {step} left atoms unlabelled: {[a['id'] for a in atoms if a['id'] not in out]}")

        cmap, imap = await asyncio.gather(
            labels(COUPLE_SYSTEM, couple_user, COUPLE_SCHEMA, "couple"),
            labels(INFER_SYSTEM, infer_user, INFER_SCHEMA, "infer"),
        )
        for a in atoms:
            c, i = cmap.get(a["id"]), imap.get(a["id"])
            if c is None or i is None:
                raise RuntimeError(f"{iid}: missing label for {a['id']}")
            a["test_coupled"] = bool(c["test_coupled"]) and not a["harness"]
            a["coupling_evidence"] = c["evidence"]
            a["grep_hits"] = hint[a["id"]]
            a["inferable"] = bool(i["inferable"])
            a["inferable_reason"] = i["reason"]

        # 4. select
        hidden = select_hidden(atoms, iid)
        flipped: list[dict] = []

        # 5-6. rewrite and validate (one retry, then un-hide what still leaks)
        agent_spec, rewrites = spec, {}
        problems: list[tuple[str, str]] = []  # (atom id, problem) found by the previous round
        for round_no in range(3):
            if not hidden:
                break
            hidden_atoms = [a for a in atoms if a["id"] in hidden]
            visible_atoms = [a for a in atoms if a["id"] not in hidden]
            relevant = [msg for aid, msg in problems if aid in hidden or aid in {a["id"] for a in visible_atoms}]
            feedback = ""
            if relevant:
                feedback = "\n\n<previous_attempt_problems>\n" + "\n".join(relevant) + "\n</previous_attempt_problems>"
            rw = await claude_json(
                client,
                REWRITE_SYSTEM,
                f"<original_spec>\n{spec}\n</original_spec>\n\n<hidden_atoms>\n{atoms_for_prompt(hidden_atoms)}\n</hidden_atoms>\n\n"
                f"<visible_atoms>\n{atoms_for_prompt(visible_atoms)}\n</visible_atoms>{feedback}",
                REWRITE_SCHEMA,
                f"rewrite{round_no}",
                logger,
            )
            agent_spec = rw["agent_spec"].strip() + "\n"
            rewrites = {x["id"]: x["text"] for x in rw["visible_atom_rewrites"] if x["id"] not in hidden}
            visible_texts = [rewrites.get(a["id"], a["text"]) for a in visible_atoms]

            problems = []
            leaking: set[str] = set()
            for a in hidden_atoms:
                hits = leaked_identifiers(a, agent_spec, visible_texts)
                if hits:
                    leaking.add(a["id"])
                    problems.append((a["id"], f"{a['id']}: the identifiers {hits} still appear in the agent spec or in a visible atom text"))
            leak_results = await asyncio.gather(*(judge_json(judges, LEAK_PROMPT.format(spec=agent_spec, atom=a["text"]), f"leak{round_no}:{a['id']}", logger) for a in hidden_atoms))
            for a, r in zip(hidden_atoms, leak_results, strict=True):
                if r.get("recoverable") is True:
                    leaking.add(a["id"])
                    problems.append((a["id"], f"{a['id']}: a reader can recover it from the agent spec ({r.get('reason', '')})"))
            items = "\n".join(f"{a['id']}: {rewrites.get(a['id'], a['text'])}" for a in visible_atoms)
            pres = await judge_json(judges, PRESERVE_PROMPT.format(spec=agent_spec, items=items), f"preserve{round_no}", logger)
            missing = [r["id"] for r in pres.get("results", []) if r.get("present") is False and r.get("id") in {a["id"] for a in visible_atoms}]
            for mid in missing:
                problems.append((mid, f"{mid}: this visible atom is no longer conveyed by the agent spec; restore its sentence verbatim"))
            logger.log(step=f"validate{round_no}", leaking=sorted(leaking), missing=missing)
            if not leaking and not missing:
                break
            if round_no == 1:
                # second failure: un-hide what still leaks, then rewrite once more
                for aid in sorted(leaking):
                    flipped.append({"id": aid, "reason": "leaks after a rewrite retry"})
                hidden = [h for h in hidden if h not in leaking]
                if missing and not leaking:
                    flipped.append({"id": None, "reason": f"preservation still failing for {missing}"})
            if round_no == 2:
                # final state still failing: record, do not loop further
                flipped.append({"id": None, "reason": f"final validation failing: leaking={sorted(leaking)} missing={missing}"})
        if not hidden:
            agent_spec, rewrites = spec, {}

        selected = list(hidden)
        last_leaking, last_missing = (sorted(leaking), missing) if hidden else ([], [])
        for a in atoms:
            a["visibility"] = "hidden" if a["id"] in hidden else "visible"
            a["selected_hidden"] = a["id"] in selected
            if a["id"] in rewrites:
                a["original_text"] = a["text"]
                a["text"] = rewrites[a["id"]]
        reconcile(atoms, last_leaking, last_missing)
        hidden = [a["id"] for a in atoms if a["visibility"] == "hidden"]
        summary = {
            "instance_id": iid,
            "n_atoms": len(atoms),
            "n_test_coupled": sum(a["test_coupled"] for a in atoms),
            "n_eligible": sum(a["test_coupled"] and not a["inferable"] and not a["core_purpose"] and not a["harness"] for a in atoms),
            "hidden": hidden,
            "hidden_by_stage": {s: sum(1 for a in atoms if a["id"] in hidden and a["stage"] == s) for s in STAGES},
            "flipped": flipped,
            "excluded": not hidden,
            "pipeline_version": PIPELINE_VERSION,
        }
        (out / "agent_spec.md").write_text(agent_spec, encoding="utf-8")
        (out / "atoms.json").write_text(json.dumps({"summary": summary, "atoms": atoms}, ensure_ascii=False, indent=1), encoding="utf-8")
        return summary


def reconcile(atoms: list[dict], leaking: list[str], missing: list[str]) -> None:
    """Make the labels true to the final agent spec when its last validation still failed.

    A hidden atom that the agent spec still conveys is visible in effect; a visible atom the rewrite
    dropped is hidden in effect (the simulator may disclose it). Both are flagged so the recovery
    analysis can count only the atoms selected by the hiding rule.
    """
    for a in atoms:
        if a["id"] in leaking and a["visibility"] == "hidden":
            a["visibility"] = "visible"
            a["leaked_in_agent_spec"] = True
        if a["id"] in missing and a["visibility"] == "visible":
            a["visibility"] = "hidden"
            a["lost_in_rewrite"] = True


def reconcile_existing() -> None:
    """Apply ``reconcile`` to tasks built before it existed, from the last validation in their log."""
    for path in sorted(ATOMS_DIR.glob("*/atoms.json")):
        data = json.loads(path.read_text())
        atoms = data["atoms"]
        if any("selected_hidden" in a for a in atoms):
            continue
        rows = [json.loads(x) for x in (path.parent / "log.jsonl").read_text().splitlines() if x.strip()]
        last = [r for r in rows if r.get("step", "").startswith("validate")]
        for a in atoms:
            a["selected_hidden"] = a["visibility"] == "hidden"
        if last and data["summary"]["hidden"] and any("final validation" in f["reason"] for f in data["summary"]["flipped"]):
            reconcile(atoms, last[-1]["leaking"], last[-1]["missing"])
        data["summary"]["hidden"] = [a["id"] for a in atoms if a["visibility"] == "hidden"]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


async def main_async(args) -> None:
    ids = read_ids(args.ids)
    if args.only:
        ids = [i for i in ids if i in set(args.only.split(","))]
    tasks = load_tasks(ids)
    if args.limit:
        tasks = tasks[: args.limit]
    client = anthropic.AsyncAnthropic(max_retries=4, timeout=1200.0)
    judges = [openai.AsyncOpenAI(base_url=u, api_key="EMPTY", timeout=600.0, max_retries=2) for u in JUDGE_BASE_URLS]
    sem = asyncio.Semaphore(args.concurrency)
    results = await asyncio.gather(*(build_one(t, client, judges, sem) for t in tasks), return_exceptions=True)
    ok = [r for r in results if isinstance(r, dict)]
    errors = [(t["instance_id"], r) for t, r in zip(tasks, results, strict=True) if not isinstance(r, dict)]
    for iid, e in errors:
        print(f"ERROR {iid}: {type(e).__name__}: {e}", flush=True)
    n_hidden = [len(r["hidden"]) for r in ok]
    print(f"done {len(ok)}/{len(tasks)}, errors {len(errors)}, excluded {sum(r['excluded'] for r in ok)}, flipped {sum(bool(r['flipped']) for r in ok)}")
    if n_hidden:
        print(f"hidden atoms per task: mean {sum(n_hidden) / len(n_hidden):.2f}, min {min(n_hidden)}, max {max(n_hidden)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--ids", default=str(SUBSET_IDS))
    p.add_argument("--only", help="comma-separated instance ids")
    p.add_argument("--limit", type=int)
    p.add_argument("--concurrency", type=int, default=16)
    p.add_argument("--reconcile", action="store_true", help="apply the final-validation reconcile to existing tasks and exit")
    args = p.parse_args()
    load_env_file()
    if args.reconcile:
        reconcile_existing()
        return
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
