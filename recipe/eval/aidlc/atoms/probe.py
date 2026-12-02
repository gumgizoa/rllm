"""Stage 2 of the hidden-atom pipeline: probe which candidate atoms an engineer can find out from the repository.

A coding agent (Claude Sonnet 5.5, openhands-sdk through rLLM, condition ``probe``: the task's own container at the
base commit, no network, no tests) gets the spec without the candidate atoms and one question per candidate,
explores the repository and answers. An atom whose content a sample recovers exactly, with evidence that determines
it, is derivable and becomes visible again. Because restoring derivable atoms adds information, the rest are probed
again with that spec, until a round derives nothing (a fixed point), nothing is left, or MAX_ROUNDS.

Per round r, per task (state in <work dir>/<task id>/state.json):

  prepare   round 1: one question per candidate (Claude Opus); every round: the probe spec without the atoms still
            hidden (minimal-edit rewrite, own-identifier leak check). Writes <work dir>/round<r>/<task id>/
            probe_spec.md and instruction.md (the probe condition's instruction).
  probe     rllm eval with condition probe (atoms/config/probe-agent.yaml, probe_dir <work dir>/round<r>), SAMPLES
            rollouts per task; every rollout saves answers.json under <probe runs dir>/<run>/probe-r<r>/rollouts/<task id>/.
  grade     every sample's answers against the atoms (Claude Opus): exact / partial / none, supported or not.
"""

from __future__ import annotations

import asyncio
import json
import os
import shlex
import sys
from pathlib import Path

from aidlc_exp.atoms.labels import atoms_for_prompt, load_labels
from aidlc_exp.atoms.llm import Logger, claude_json
from aidlc_exp.atoms.prompts import GRADE_SCHEMA, GRADE_SYSTEM, PROBE_INSTRUCTION, QUESTION_SCHEMA, QUESTION_SYSTEM, REWRITE_SCHEMA, REWRITE_SYSTEM
from aidlc_exp.atoms.tasks import TaskSet
from aidlc_exp.common import BENCH_DIR, REPO_DIR

CONFIG_DIR = BENCH_DIR / "atoms" / "config"  # probe-agent.yaml (agent kwargs), probe-sampling.yaml, probe-litellm.yaml (proxy)
MAX_ROUNDS = 5
SAMPLES = 2  # probe rollouts per task and round; an atom any of them recovers is derivable
PROBE_BASE_URL = os.environ.get("AIDLC_PROBE_BASE_URL", "http://127.0.0.1:18100/v1")  # LiteLLM, atoms/config/probe-litellm.yaml
PROBE_MODEL = "openai/claude-sonnet-5-5"
COMMON_WORDS = {"true", "false", "none", "null", "error", "string", "config", "default", "value", "name"}


def identifier_hits(atom: dict, text: str) -> list[str]:
    """The atom's own identifiers (4+ characters, not a common word) that occur in ``text``."""
    return [i for i in atom.get("own_identifiers") or [] if len(i.strip()) >= 4 and i.strip().lower() not in COMMON_WORDS and i.strip() in text]


def load_state(ts: TaskSet, task_id: str) -> dict:
    path = ts.work_dir / task_id / "state.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def save_state(ts: TaskSet, task_id: str, state: dict) -> None:
    (ts.work_dir / task_id).mkdir(parents=True, exist_ok=True)
    (ts.work_dir / task_id / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def round_dir(ts: TaskSet, rnd: int) -> Path:
    return ts.work_dir / f"round{rnd}"


async def rewrite_spec(client, spec: str, atoms: list[dict], hidden: list[str], logger: Logger, step: str) -> tuple[str, list[str]]:
    """Minimal-edit rewrite of ``spec`` without ``hidden``; returns the spec and the hidden atoms that still leak."""
    hidden_atoms = [a for a in atoms if a["id"] in hidden]
    visible_atoms = [a for a in atoms if a["id"] not in hidden]
    feedback, leaking, text = "", [], spec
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


async def prepare_task(ts: TaskSet, task_id: str, rnd: int, client) -> str:
    rdir = round_dir(ts, rnd) / task_id
    if (rdir / "instruction.md").is_file():
        return "exists"
    labels = load_labels(ts, task_id)
    spec, atoms = labels["spec"], labels["atoms"]
    state = load_state(ts, task_id)
    if rnd == 1:
        candidates = labels["candidates"]
        state = {"task": task_id, "candidates": candidates, "hidden": candidates, "rounds": [], "questions": {}}
        if not candidates:
            save_state(ts, task_id, {**state, "done": True})
            return "no candidates"
    else:
        if state.get("done"):
            return "done"
        if not state.get("rounds") or state["rounds"][-1]["round"] != rnd - 1:
            raise RuntimeError(f"{task_id}: round {rnd - 1} is not graded")
    logger = Logger(ts.work_dir / task_id / f"log-round{rnd}-prepare.jsonl")
    hidden = state["hidden"]
    text, leaking = await rewrite_spec(client, spec, atoms, hidden, logger, f"round{rnd}")
    if leaking:
        # still in the spec after three rewrites: the engineer has it anyway
        hidden = [h for h in hidden if h not in leaking]
        state.setdefault("leaked_in_spec", []).extend(leaking)
        if not hidden:
            save_state(ts, task_id, {**state, "hidden": [], "done": True})
            return "done (the rest stays in the spec)"
    by_id = {a["id"]: a for a in atoms}
    questions = state["questions"]
    missing = [h for h in hidden if h not in questions]
    if missing:
        feedback, problems, new = "", [], {}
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
            raise RuntimeError(f"{task_id}: questions still failing: {problems}")
        questions.update(new)
    state["hidden"] = hidden
    qtext = "\n\n".join(f"[{h}] {questions[h]}" for h in hidden)
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "probe_spec.md").write_text(text, encoding="utf-8")
    (rdir / "instruction.md").write_text(PROBE_INSTRUCTION.format(spec=text.strip(), questions=qtext, ids=", ".join(hidden)), encoding="utf-8")
    save_state(ts, task_id, state)
    return f"{len(hidden)} questions"


def needs_probe(ts: TaskSet, task_id: str, rnd: int) -> bool:
    state = load_state(ts, task_id)
    return bool(state) and not state.get("done") and (round_dir(ts, rnd) / task_id / "instruction.md").is_file() and not any(r["round"] == rnd for r in state["rounds"])


def probe_command(ts: TaskSet, rnd: int, run: str, task_ids: list[str], concurrency: int) -> tuple[list[str], dict[str, str]]:
    """The ``rllm eval`` call (and its extra environment) that probes ``task_ids`` in round ``rnd``."""
    idx = ts.index()
    indices = ",".join(str(idx[i]) for i in sorted(task_ids, key=idx.__getitem__))
    out = probe_run_dir(ts, run, rnd)
    kwargs = f"config={CONFIG_DIR / 'probe-agent.yaml'},probe_dir={round_dir(ts, rnd)},run_dir={out}"
    cmd = [
        str(Path(sys.executable).with_name("rllm")), "eval", ts.rllm_dataset, "--split", ts.rllm_split,
        "--agent", "aidlc_exp.harness:AidlcOpenHandsHarness", "--agent-image", "auto", "--agent-kwargs", kwargs,
        "--sampling-params", f"@{CONFIG_DIR / 'probe-sampling.yaml'}", "--attempts", str(SAMPLES),
        "--concurrency", str(concurrency), "--sandbox-concurrency", str(concurrency),
        "--hide-git-history", "--no-agent-network", "--verify-network", "--sandbox-backend", "docker", "--no-ui",
        "--base-url", PROBE_BASE_URL, "--model", PROBE_MODEL,
        "--episodes-dir", str(out), "--task-indices", indices,
    ]  # fmt: skip
    # no RLLM_ROLLOUT_TIMEOUT_S: the harness enforces the agent budget (probe-agent.yaml) itself
    env = {}
    if ts.restored_images:
        env["RLLM_SKIP_BUILD_IF_EXISTS"] = "1"  # images restored from a registry have no build cache: use them as they are
    return cmd, env


async def run_probe(ts: TaskSet, rnd: int, run: str, task_ids: list[str], concurrency: int, log: Path) -> int:
    cmd, env = probe_command(ts, rnd, run, task_ids, min(concurrency, len(task_ids)))
    log.parent.mkdir(parents=True, exist_ok=True)
    probe_run_dir(ts, run, rnd).mkdir(parents=True, exist_ok=True)
    print(f"round {rnd}: probing {len(task_ids)} tasks, log {log}\n  {' '.join(f'{k}={v}' for k, v in env.items())} {shlex.join(cmd)}", flush=True)
    with log.open("w") as f:
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=f, stderr=asyncio.subprocess.STDOUT, cwd=REPO_DIR, env={**os.environ, **env})
        return await proc.wait()


def probe_run_dir(ts: TaskSet, run: str, rnd: int) -> Path:
    """The probe rollouts of one round: rLLM's episodes and the harness's rollouts/ (like a benchmark condition)."""
    return ts.probe_runs_dir / run / f"probe-r{rnd}"


def find_answers(ts: TaskSet, run: str, rnd: int, task_id: str) -> list[Path]:
    """Every probe sample of this task and round: one answers.json per rollout directory."""
    return sorted((probe_run_dir(ts, run, rnd) / "rollouts" / task_id).glob("attempt*/answers.json"))


async def grade_sample(ts: TaskSet, task_id: str, rnd: int, k: int, path: Path, hidden: list[str], questions: dict, by_id: dict, client) -> dict:
    try:
        answers = {x["question_id"]: x for x in json.loads(path.read_text())["answers"]}
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise RuntimeError(f"{task_id}: unreadable answers {path}: {e}") from e
    fields = {"answer": "(no answer)", "basis": "", "evidence": ""}
    items = [{"id": h, "atom": by_id[h]["text"], "question": questions[h], **{f: (answers.get(h) or {}).get(f, d) for f, d in fields.items()}} for h in hidden]
    logger = Logger(ts.work_dir / task_id / f"log-round{rnd}-grade{k}.jsonl")
    got = await claude_json(client, GRADE_SYSTEM, json.dumps(items, ensure_ascii=False, indent=1), GRADE_SCHEMA, f"round{rnd}-grade{k}", logger)
    grades = {g["id"]: g for g in got["grades"] if g["id"] in hidden}
    if set(grades) != set(hidden):
        raise RuntimeError(f"{task_id}: grades missing for {sorted(set(hidden) - set(grades))}")
    for h in hidden:
        # derivable: recovered exactly and the evidence determines it (whether the engineer also remembered the
        # upstream project, from_recall, does not matter: the repository settles it)
        grades[h]["derivable"] = grades[h]["verdict"] == "exact" and grades[h]["supported"]
        grades[h]["answer"] = answers.get(h) or {}
    return {"file": str(path), "grades": grades}


async def grade_task(ts: TaskSet, task_id: str, rnd: int, run: str, client, min_samples: int = SAMPLES) -> str:
    state = load_state(ts, task_id)
    if not state or state.get("done") or not state.get("hidden"):
        return "done"
    if any(r["round"] == rnd for r in state["rounds"]):
        return "graded"
    paths = find_answers(ts, run, rnd, task_id)
    if len(paths) < min_samples:
        return f"{len(paths)}/{min_samples} samples"
    by_id = {a["id"]: a for a in load_labels(ts, task_id)["atoms"]}
    hidden = state["hidden"]
    samples = await asyncio.gather(*(grade_sample(ts, task_id, rnd, k, p, hidden, state["questions"], by_id, client) for k, p in enumerate(paths)))
    # derivable when any sample recovers it: the question is whether an engineer can find it out
    derived = [h for h in hidden if any(s["grades"][h]["derivable"] for s in samples)]
    state["rounds"].append({"round": rnd, "probed": hidden, "derived": derived, "samples": samples})
    state["hidden"] = [h for h in hidden if h not in derived]
    state["done"] = not derived or not state["hidden"] or rnd >= MAX_ROUNDS
    save_state(ts, task_id, state)
    return f"derived {len(derived)}/{len(hidden)} ({len(samples)} samples)"
