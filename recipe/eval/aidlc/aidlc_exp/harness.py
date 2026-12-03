"""rLLM harness for the AI-DLC SWE experiment: openhands-sdk + Gate Router + user-simulator + UAT.

Use with ``rllm eval ... --agent aidlc_exp.harness:AidlcOpenHandsHarness --agent-kwargs config=config/aidlc-c6.yaml,...``
(``aidlc_exp`` installed editable; README). It subclasses rLLM's native openhands-sdk harness,
so the agent image, gateway, sandbox, network and git-history settings are the same as a plain
``--agent openhands-sdk`` run. What changes is ``run()``:

- the in-sandbox runner (``runner.py``) runs the conversation one turn at a time and waits for a
  reply file between turns;
- on the host, this harness snapshots the workspace each turn (a shadow git directory outside the
  repository), observes the turn (``router.py``), lets the workflow state machine (``workflow.py``,
  ``docs/gate-router.md``) decide what it means, and replies as the user: the user-simulator
  for questions and approvals, fixed messages and (with ``intervention: on``) workflow fallbacks
  otherwise, the UAT runner after the final finish (C6). Every turn writes ``records/turn-N.json``;
- before the verifier runs, ``aidlc-docs/`` is copied to the host and removed from the repository,
  so the verifier grades code only.

Agent kwargs: ``config`` names a YAML file of agent kwargs (``config/aidlc-<condition>.yaml``, relative to the
benchmark root); the other kwargs override its values, e.g. ``config=config/aidlc-c6.yaml,uat=off,intervention=on``.
The Claude API key of the user-simulator comes from the environment or the benchmark's ``.env``.

Conditions (``condition``):
  c1  original spec, no workflow, no interaction (one turn, as plain openhands-sdk)
  c2  original spec, AI-DLC SWE, user-simulator (every atom visible)
  c6  agent spec (hidden atoms removed), AI-DLC SWE, user-simulator, then the UAT runner after the
      final finish (``uat_level`` L0-L3, ``uat_rounds`` k). Round 0 of the UAT is the outcome without
      UAT feedback on the same trajectory (resolve@0). With ``uat=off``
      the rollout ends at the final finish like c2 (an ablation, e.g. training without UAT).
  probe  hidden-atom probe (``aidlc_exp.atoms.probe``): one turn like c1 with the instruction
      ``<probe_dir>/<instance_id>/instruction.md`` (a spec without the candidate atoms and questions
      about them). The agent explores the repository read-only and writes ``/tmp/atom_probe/answers.json``,
      which is saved as ``answers.json``; the repository is then reset to the base commit.
  auto  per task, the condition its atoms.json names: c6 when it has hidden atoms, c2 otherwise (a training set
      that mixes both, e.g. recipe/grpo/aidlc)

A rollout that overflows the model context is scored as failed by default (``context_overflow: fail``: the repository
goes back to the base commit before the verifier runs); ``context_overflow: grade`` lets the verifier grade the
repository as the agent left it (training: the budget-exhausted reward scaling then applies).

``run`` returns an Episode whose termination reason maps the orchestrator's end (TERMINATIONS) and whose metrics
carry the workflow measures of the rollout (``aidlc/*``: compliance, deviations, clean stages, how far the workflow
got, shortcuts, questions, recovery; ``analyze.process_measures``), which the trainer logs per batch. After the
verifier, the engine calls ``verified_metrics`` for the measures that need the verdict (clean and resolved, resolve
rate with and without every stage clean; ``analyze.verified_measures``).

Every rollout writes its logs to ``<run_dir>/rollouts/<task id>/<session>/``. ``run_dir`` is the condition directory,
the same directory as ``rllm eval --episodes-dir`` (default ``$RLLM_HOME/eval_results/aidlc/default/<condition>``).
"""

from __future__ import annotations

import base64
import hashlib
import importlib.resources
import json
import logging
import re
import shlex
import time
from pathlib import Path

import yaml

from rllm.harnesses.openhands_sdk import _RUNNER_SOURCE, OpenHandsSdkHarness
from rllm.sandbox.protocol import Sandbox
from rllm.timeouts import agent_timeout_for
from rllm.types import AgentConfig, Episode, Task, Trajectory
from rllm.workflows.workflow import TerminationReason

from . import compliance, qfile, router, uat, workflow
from .common import ATOMS_DIR, BENCH_DIR, RULES_DIR, load_env_file, results_dir
from .judge import make_judge
from .simulator import UserSimulator, render_task_brief, require_litellm_patch

logger = logging.getLogger(__name__)


ORCH = "/opt/aidlc-orch"
IPC = f"{ORCH}/ipc"
RULES_TARGET = "/opt/aidlc-swe"
SHADOW = f"{ORCH}/shadow.git"
EXEC_ATTEMPTS = 4  # sh(): attempts of an orchestrator command on a docker exec stream error
REVIEW_DIR = f"{ORCH}/review"
SHADOW_EXCLUDES = "node_modules/\n__pycache__/\n*.pyc\n.pytest_cache/\n.mypy_cache/\n.ruff_cache/\n.cache/\n.gocache/\n"

CONDITIONS = ("c1", "c2", "c6", "probe", "auto")
# orchestrator end -> rLLM termination reason (rllm.workflows.workflow.TerminationReason); the other ends (completed,
# stalled, finish_early, uat_*) are left to the engine, which stamps ENV_DONE. Budget ends are what the GRPO recipe's
# reward scaling reads; errors are what compact_filtering drops.
TERMINATIONS = {
    "agent_timeout": TerminationReason.AGENT_TIMEOUT,
    "step_limit": TerminationReason.MAX_TURNS_EXCEEDED,
    "context_exceeded": TerminationReason.MAX_PROMPT_LENGTH_EXCEEDED,
    "error": TerminationReason.ERROR,
    "orchestrator_error": TerminationReason.ERROR,
}
PROBE_ANSWERS = "/tmp/atom_probe/answers.json"


def _aidlc_path(p: str) -> Path:
    return Path(p) if Path(p).is_absolute() else BENCH_DIR / p


# the text before the task instruction in c2 and c6 (``instruction_prefix``): "plain" names the workflow only;
# "stage_by_stage" also tells the agent to start with Workspace Detection and Reverse Engineering and not to touch the
# repository before Code Generation, for models that otherwise write code in their first turn
INSTRUCTION_PREFIXES = {
    "plain": "Using AI-DLC, implement the following change.",
    "stage_by_stage": """\
Using AI-DLC, implement the following change.

Follow the AI-DLC workflow in your system prompt exactly; it overrides your usual way of working. Do not
modify any repository file until the Code Generation stage. Start now with Workspace Detection and
Reverse Engineering only: read their rule files under `/opt/aidlc-swe/aws-aidlc-rule-details/inception/`,
write the documents those rules require under `aidlc-docs/`, and end your turn with the Reverse
Engineering completion message.

The change request:""",
}


# The runner is alive when its process exists and is not a zombie: sandboxes run ``sleep infinity`` as PID 1,
# which never reaps children, so a runner killed by the kernel (e.g. the container's OOM killer during a test
# run) stays as a zombie that ``kill -0`` still reports as alive.
RUNNER_ALIVE = f"(p=$(cat {ORCH}/runner.pid 2>/dev/null) && [ -r /proc/$p/stat ] && [ \"$(sed 's/.*) //' /proc/$p/stat | cut -c1)\" != Z ])"


class AidlcOpenHandsHarness(OpenHandsSdkHarness):
    """openhands-sdk under the AI-DLC SWE workflow with a Gate Router and a user-simulator."""

    # same name as the native harness: reuses its baked agent image (rllm.sandbox.agent_image)
    name = "openhands-sdk"

    condition: str = "c1"
    # user-simulator: a LiteLLM model string and the file of its litellm.completion kwargs (effort, prompt caching,
    # server-side fallback, api_base, sampling; relative to the benchmark root), e.g. hosted_vllm/Qwen3.8-Flash-Next
    # with config/sim-qwen3_8-flash-next.yaml
    sim_model: str = "anthropic/claude-sonnet-5-5"
    sim_sampling: str = "config/sim-claude-sonnet-5-5.yaml"
    # stage judge (docs/gate-router.md 6): a LiteLLM model string and the file of its litellm.completion kwargs
    judge_model: str = "hosted_vllm/Qwen3.8-Flash-Next"
    judge_sampling: str = "config/judge-qwen3_8-flash-next.yaml"
    # C6 acceptance after the final finish: "on", or "off" to end at the finish like C2 (training without UAT)
    uat: str = "on"
    uat_level: str = "L2"
    uat_rounds: int = 3
    condenser_max_tokens: int = 0  # 0 = no condenser; a context overflow ends the run and is scored as failed
    # Gate Router (docs/gate-router.md): workflow fallbacks and warnings on or off; review rounds
    # per stage before an automatic approval; turns without progress before the episode ends (stalled)
    intervention: str = "off"
    max_review_rounds: int = 3
    max_stall_turns: int = 3
    # description of the finish tool: "sdk" (openhands default) or "neutral" (runner.NEUTRAL_FINISH_DESCRIPTION)
    finish_tool: str = "sdk"
    # condition directory (also rllm eval --episodes-dir): rollouts go to <run_dir>/rollouts/
    run_dir: str = ""
    # probe condition: directory with <task id>/instruction.md
    probe_dir: str = ""
    # atoms of c2/c6 (atoms.json, agent_spec.md, original_spec.md per task), relative to the benchmark root or absolute
    atoms_dir: str = ""
    # prompt variants: the rules directory (aws-aidlc-rules/ and aws-aidlc-rule-details/, relative to the benchmark
    # root); the text before the task instruction (INSTRUCTION_PREFIXES); turns after which a workflow rollout ends
    # (0 = no limit), termination "turn_cap", to look at the first turns cheaply
    rules_dir: str = ""
    instruction_prefix: str = "plain"
    # context overflow: "fail" (reset to the base commit, scored as failed) or "grade" (graded as the agent left it)
    context_overflow: str = "fail"
    max_turns: int = 0

    def configure(self, overrides: dict) -> dict:
        kwargs = dict(overrides.get("agent_kwargs") or {})
        if "config" in kwargs:
            # the config file's values first, the other kwargs on top
            base = yaml.safe_load(_aidlc_path(str(kwargs.pop("config"))).read_text(encoding="utf-8")) or {}
            kwargs = {**base, **kwargs}
        load_env_file()  # the user-simulator's API key, unless already in the environment
        mine = {}
        own_keys = (
            "condition", "sim_model", "sim_sampling", "judge_model", "judge_sampling", "uat", "uat_level", "uat_rounds", "condenser_max_tokens",
            "max_review_rounds", "run_dir", "finish_tool", "probe_dir", "atoms_dir",
            "intervention", "max_stall_turns", "rules_dir", "instruction_prefix", "max_turns", "context_overflow",
        )  # fmt: skip
        for key in own_keys:
            if key in kwargs:
                mine[key] = kwargs.pop(key)
        overrides = {**overrides, "agent_kwargs": kwargs}
        leftovers = super().configure(overrides)
        if "condition" in mine:
            self.condition = str(mine["condition"]).lower()
        if self.condition not in CONDITIONS:
            raise ValueError(f"condition must be one of {CONDITIONS}, got {self.condition!r}")
        str_keys = ("sim_model", "sim_sampling", "judge_model", "judge_sampling", "uat_level", "run_dir", "finish_tool", "probe_dir", "atoms_dir")
        for key in (*str_keys, "intervention", "uat", "rules_dir", "instruction_prefix", "context_overflow"):
            if key in mine:
                setattr(self, key, str(mine[key]))
        for key in ("uat_rounds", "condenser_max_tokens", "max_review_rounds", "max_stall_turns", "max_turns"):
            if key in mine:
                setattr(self, key, int(mine[key]))
        self.intervention = {"true": "on", "false": "off"}.get(self.intervention.lower(), self.intervention.lower())
        if self.intervention not in ("on", "off"):
            raise ValueError("intervention must be on or off")
        self.uat = {"true": "on", "false": "off"}.get(self.uat.lower(), self.uat.lower())
        if self.uat not in ("on", "off"):
            raise ValueError("uat must be on or off")
        if self.finish_tool not in ("sdk", "neutral"):
            raise ValueError("finish_tool must be sdk or neutral")
        if self.uat_level not in uat.LEVELS:
            raise ValueError(f"uat_level must be one of {uat.LEVELS}")
        if self.instruction_prefix not in INSTRUCTION_PREFIXES:
            raise ValueError(f"instruction_prefix must be one of {sorted(INSTRUCTION_PREFIXES)}")
        self.run_dir = str(Path(self.run_dir).expanduser().resolve() if self.run_dir else results_dir() / "default" / self.condition)
        self.atoms_dir = str(_aidlc_path(self.atoms_dir) if self.atoms_dir else ATOMS_DIR)
        self.rules_dir = str(_aidlc_path(self.rules_dir) if self.rules_dir else RULES_DIR)
        if not (Path(self.rules_dir) / "aws-aidlc-rules" / "core-workflow.md").is_file():
            raise ValueError(f"rules_dir {self.rules_dir} has no aws-aidlc-rules/core-workflow.md (install aidlc_exp editable: uv pip install -e recipe/eval/aidlc)")
        self.sim_settings()  # the simulator's and the judge's sampling files must load (fail at configure, not per rollout)
        self.judge_settings()
        if self.context_overflow not in ("fail", "grade"):
            raise ValueError("context_overflow must be fail or grade")
        if self.condition in ("c2", "c6", "auto"):
            require_litellm_patch(self.sim_model)
            require_litellm_patch(self.judge_model)
        if self.condition == "probe" and not self.probe_dir:
            raise ValueError("condition probe needs probe_dir")
        return leftovers

    def judge_settings(self) -> dict:
        """litellm.completion kwargs of the stage judge, from the judge_sampling file."""
        return yaml.safe_load(_aidlc_path(self.judge_sampling).read_text(encoding="utf-8")) or {}

    def sim_settings(self) -> dict:
        """litellm.completion kwargs of the user-simulator, from the sim_sampling file."""
        return yaml.safe_load(_aidlc_path(self.sim_sampling).read_text(encoding="utf-8")) or {}

    # ------------------------------------------------------------------ run

    def run(self, task: Task, config: AgentConfig, *, env: Sandbox) -> Episode | None:
        return Orchestrator(self, task, config, env).run()

    def verified_metrics(self, episode: Episode) -> dict[str, float]:
        """Measures that need the verdict (``analyze.verified_measures``), called by the engine after the verifier:
        clean and resolved, and the resolve rate with and without every stage clean. Read from the episode's own
        ``aidlc/*`` metrics; nothing when the rollout ran no workflow."""
        from .analysis.analyze import verified_measures

        m = episode.metrics
        if "aidlc/all_clean" not in m:
            return {}
        return {f"aidlc/{k}": v for k, v in verified_measures(bool(m["aidlc/all_clean"]), float(m["aidlc/clean_share"]), bool(episode.is_correct)).items()}


class Orchestrator:
    def __init__(self, h: AidlcOpenHandsHarness, task: Task, config: AgentConfig, sandbox: Sandbox):
        self.h, self.task, self.config, self.sb = h, task, config, sandbox
        # harbor-format task: the task directory is <dataset_dir>/<instance_id>/
        self.task_dir = Path(task.dataset_dir) / task.sub_dir if task.sub_dir else Path(task.dataset_dir)
        self.iid = self.task_dir.name if self.task_dir.name.startswith("instance_") else str(task.id).rsplit("/", 1)[-1].split(":")[0]
        self.workdir = task.metadata.get("workdir") or "/app"
        # rollouts may run in another process than configure (training): the simulator's and judge's API keys
        load_env_file()
        self.cond = task_condition(h.atoms_dir, self.iid) if h.condition == "auto" else h.condition
        self.workflow = self.cond in ("c2", "c6")
        # session uid ends with ":<attempt>"; keep the attempt index, plus a timestamp against reruns
        attempt = (config.session_uid or "").rsplit(":", 1)[-1] if config.session_uid and ":" in config.session_uid else "0"
        session = f"attempt{attempt}-{time.strftime('%m%d%H%M%S')}"
        self.log_dir = Path(h.run_dir) / "rollouts" / self.iid / session
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.tracker = workflow.Tracker(
            condition=self.cond, intervention=h.intervention == "on", max_review_rounds=h.max_review_rounds, max_stall_turns=h.max_stall_turns, uat_rounds=h.uat_rounds, uat=h.uat == "on"
        )
        self.answers_written: dict[str, dict[int, str]] = {}  # question file -> {number: answer} written by the orchestrator
        self.judge = make_judge(h.judge_model, h.judge_settings(), log=self.event)
        self.audit_overwrites = 0
        self.events_path = self.log_dir / "events.jsonl"
        self.agent_seconds = 0.0
        self.sim: UserSimulator | None = None
        self.uat_rounds: list[dict] = []
        self.uat_base: str | None = None  # shadow commit the acceptance rollback restores aidlc-docs/ to
        self.uat_tested: str | None = None  # hash of the code patch of the last acceptance run
        self.summary: dict = {
            "instance_id": self.iid,
            "condition": self.cond,
            "intervention": h.intervention if self.workflow else None,
            "uat": h.uat if self.cond == "c6" else None,
            "uat_level": h.uat_level if self.cond == "c6" and h.uat == "on" else None,
            "atoms_dir": h.atoms_dir if self.workflow else None,
        }

    # --------------------------------------------------------- sandbox helpers

    def sh(self, cmd: str, timeout: float = 600) -> str:
        """Run an orchestrator command in the sandbox (every caller's command is safe to run again).

        docker-py can lose its place in the multiplexed exec stream when the docker daemon is loaded and
        raises ``ValueError: <n> is not a valid stream``. That is a read error on the host, so the command is retried.
        """
        for attempt in range(EXEC_ATTEMPTS):
            try:
                return self.sb.exec(cmd, timeout=timeout, user="root") or ""
            except ValueError as e:
                if "is not a valid stream" not in str(e) or attempt == EXEC_ATTEMPTS - 1:
                    raise
                logger.warning("sandbox exec stream error (%s), retrying: %s", e, cmd[:120])
                time.sleep(2 * (attempt + 1))
        raise AssertionError("unreachable")

    def sg(self, args: str, timeout: float = 900) -> str:
        opts = "-c safe.directory='*' -c core.quotepath=off -c user.name=aidlc -c user.email=aidlc@localhost"
        return self.sh(f"git --git-dir={SHADOW} --work-tree={shlex.quote(self.workdir)} {opts} {args}", timeout=timeout)

    def put(self, path: str, content: str) -> None:
        b64 = base64.b64encode(content.encode("utf-8")).decode()
        parent = shlex.quote(path.rsplit("/", 1)[0])
        # chunked: one exec argument is limited to 128 KB; each chunk goes to its own file so that
        # running a command again (``sh`` retries) never appends a chunk twice
        q = shlex.quote(path)
        self.sh(f"mkdir -p {parent} && rm -f {q}.b64.*")
        chunks = range(0, len(b64), 60000)
        for n, i in enumerate(chunks):
            self.sh(f"printf %s {b64[i : i + 60000]} > {q}.b64.{n:05d}")
        parts = " ".join(f"{q}.b64.{n:05d}" for n in range(len(chunks)))
        self.sh(f"cat {parts} /dev/null | base64 -d > {q}.tmp && mv {q}.tmp {q} && rm -f {q}.b64.*")

    def read_text(self, rel: str) -> str | None:
        path = rel if rel.startswith("/") else f"{self.workdir}/{rel}"
        out = self.sh(f"if [ -f {shlex.quote(path)} ]; then echo __OK__; base64 -w0 {shlex.quote(path)}; fi")
        if not out.startswith("__OK__"):
            return None
        return base64.b64decode(out[len("__OK__") :].strip()).decode("utf-8", errors="replace")

    def event(self, **row) -> None:
        row = {"ts": round(time.time(), 1), **row}
        with self.events_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    # --------------------------------------------------------- setup

    def instruction(self) -> str:
        if self.cond == "probe":
            return (Path(self.h.probe_dir) / self.iid / "instruction.md").read_text(encoding="utf-8")
        base = str(self.task.instruction).strip()
        if self.cond == "c6":
            spec = (Path(self.h.atoms_dir) / self.iid / "agent_spec.md").read_text(encoding="utf-8")
            base = instruction_with_spec(base, spec)
        if not self.workflow:
            return base
        return INSTRUCTION_PREFIXES[self.h.instruction_prefix] + "\n\n" + base

    def setup(self) -> dict:
        h = self.h
        env_vars = h.build_env(self.task, self.config)
        h.write_configs(self.sb, self.task, self.config, env_vars)  # ships rLLM's runner, probes the SDK
        self.sh(f"rm -rf {ORCH} && mkdir -p {IPC} {REVIEW_DIR}")
        self.sb.upload_file(str(_RUNNER_SOURCE), f"{ORCH}/openhands_sdk_runner.py")
        with importlib.resources.as_file(importlib.resources.files("aidlc_exp") / "runner.py") as runner_py:
            self.sb.upload_file(str(runner_py), f"{ORCH}/aidlc_runner.py")
        self.put(f"{ORCH}/instruction.md", self.instruction())
        if self.workflow:
            self.sh(f"rm -rf {RULES_TARGET} && mkdir -p {RULES_TARGET}")
            rules = Path(self.h.rules_dir)
            self.sb.upload_dir(str(rules / "aws-aidlc-rule-details"), f"{RULES_TARGET}/aws-aidlc-rule-details")
            self.sh(f"chmod -R a+rX {RULES_TARGET}")
            self.put(f"{ORCH}/system_suffix.md", (rules / "aws-aidlc-rules" / "core-workflow.md").read_text(encoding="utf-8"))
        # shadow git: per-turn snapshots without touching the repository's own .git
        self.sh(f"git --git-dir={SHADOW} init -q && mkdir -p {SHADOW}/info && printf %s {shlex.quote(SHADOW_EXCLUDES)} > {SHADOW}/info/exclude")
        self.sg("add -A", timeout=1800)
        self.sg("commit -q --allow-empty -m base", timeout=1800)
        self.base = self.sg("rev-parse HEAD").strip()
        self.sh(f"chmod 700 {ORCH}")
        return env_vars

    def start_runner(self, env_vars: dict) -> None:
        h = self.h
        args = [
            f"--instruction-file={ORCH}/instruction.md",
            f"--ipc-dir={IPC}",
            f"--max-steps={h.max_iterations or 500}",
            f"--condenser-max-tokens={h.condenser_max_tokens}",
        ]
        if self.workflow:
            args.append(f"--system-suffix-file={ORCH}/system_suffix.md")
        if h.strict_tool_calls:
            args.append("--strict-tool-calls")
        args.append(f"--finish-tool={h.finish_tool}")
        exports = "; ".join(f"export {k}={shlex.quote(v)}" for k, v in env_vars.items() if v is not None)
        py = h._mount_python()
        inner = (
            f"{exports}; cd {shlex.quote(self.workdir)}; "
            f'OH_PY={shlex.quote(py)}; "$OH_PY" -I -c "import openhands.sdk" 2>/dev/null || OH_PY=/opt/openhands-sdk-venv/bin/python; '
            f'exec "$OH_PY" -I {ORCH}/aidlc_runner.py {" ".join(shlex.quote(a) for a in args)}'
        )
        self.sh(f"nohup setsid bash -c {shlex.quote(inner)} > {ORCH}/runner.log 2>&1 < /dev/null & echo $! > {ORCH}/runner.pid")

    # --------------------------------------------------------- turn plumbing

    def wait_turn(self, n: int, deadline: float) -> dict | None:
        path = f"{IPC}/turn-{n}.json"
        while time.time() < deadline:
            out = self.sh(f"cat {path} 2>/dev/null || ({RUNNER_ALIVE} && echo __RUNNING__ || echo __DEAD__)", timeout=60)
            if out.startswith("{"):
                return json.loads(out)
            if "__DEAD__" in out:
                return {"turn": n, "end_type": "error", "message": "", "error": "runner exited: " + self.sh(f"tail -c 3000 {ORCH}/runner.log")}
            time.sleep(3)
        return None

    def reply(self, n: int, message: str | None) -> None:
        data = {"action": "continue", "message": message} if message is not None else {"action": "stop"}
        self.put(f"{IPC}/reply-{n}.json", json.dumps(data, ensure_ascii=False))

    def snapshot(self, n: int) -> tuple[list[tuple[str, str]], set[str]]:
        """Changes of this turn as (status, path) pairs, and the binary files it added (build byproducts)."""
        self.sg("add -A", timeout=1800)
        out = self.sg("diff --cached --name-status -M HEAD")
        numstat = self.sg("diff --cached --numstat --no-renames --diff-filter=A HEAD")
        self.sg(f"commit -q --allow-empty -m turn-{n}", timeout=1800)
        changes = []
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                changes.append((parts[0][0], parts[-1]))
        new_binaries = set()
        for line in numstat.splitlines():
            parts = line.split("\t")
            if len(parts) == 3 and parts[0] == "-" and parts[1] == "-":
                new_binaries.add(parts[2])
        return changes, new_binaries

    def check_audit(self, changes: list[tuple[str, str]]) -> bool | None:
        """Compliance: audit.md is only appended to (each version extends the previous one). None: not changed."""
        if not any(p == "aidlc-docs/audit.md" for _, p in changes):
            return None
        text = self.read_text("aidlc-docs/audit.md") or ""
        prev = getattr(self, "_audit_prev", "")
        ok = True
        if prev:
            # lines of the previous version that are gone: appending (even with a touched-up last separator)
            # removes at most a line or two; rewriting or summarising earlier entries removes many
            import difflib

            removed = sum(1 for line in difflib.ndiff(prev.splitlines(), text.splitlines()) if line.startswith("- ") and line[2:].strip())
            if removed > 2:
                ok = False
                self.audit_overwrites += 1
                self.event(kind="audit_not_append_only", before_chars=len(prev), after_chars=len(text), removed_lines=removed)
        self._audit_prev = text
        return ok

    def doc_files(self) -> list[str]:
        out = self.sh(f"cd {shlex.quote(self.workdir)} && find aidlc-docs -type f -name '*.md' 2>/dev/null | sort")
        return [line.strip() for line in out.splitlines() if line.strip()]

    def code_patch(self) -> str:
        return self.sg(f"diff --binary {self.base} HEAD -- . ':(exclude)aidlc-docs'", timeout=900)

    # --------------------------------------------------------- simulator

    def simulator(self) -> UserSimulator:
        if self.sim is None:
            adir = Path(self.h.atoms_dir) / self.iid
            data = json.loads((adir / "atoms.json").read_text(encoding="utf-8"))
            atoms = data["atoms"]
            original = (adir / "original_spec.md").read_text(encoding="utf-8")
            if self.cond == "c2":
                atoms = [{**a, "visibility": "visible", "text": a.get("original_text", a["text"])} for a in atoms]
                agent_spec = original
            else:
                agent_spec = (adir / "agent_spec.md").read_text(encoding="utf-8")
            brief = render_task_brief(self.workdir, original, agent_spec, atoms)
            self.sim = UserSimulator(
                model=self.h.sim_model,
                atoms=atoms,
                task_brief=brief,
                exec_fn=lambda c: self.sh(c, timeout=120),
                repo_root=self.workdir,
                readable_roots=(self.workdir, REVIEW_DIR),
                log_dir=self.log_dir,
                sampling=self.h.sim_settings(),
            )
        return self.sim

    def handle_question(self, plan: workflow.Plan, msg: str) -> str:
        sim = self.simulator()
        gate = router.QUESTION_GATE.get(plan.stage) or router.APPROVAL_GATE.get(plan.stage, "G?")
        res = sim.question_gate(gate, router.STAGE_NAMES[plan.stage], plan.question_files, msg)
        written = []
        for qf in plan.question_files:
            answers = res.answers.get(qf.path, {})
            # questions the simulator could not answer get the not-specified sentence (logged)
            for n in qf.unanswered():
                if n not in answers:
                    q = qf.get(n)
                    answers[n] = qfile.format_answer(q.other_letter or q.option_letters[-1], "Not specified in the requirements; use your judgment.", q.other_letter)
                    self.event(kind="sim_fallback_answer", file=qf.path, question=n)
            text = self.read_text(qf.path)
            if text is None or qfile.sha256(text) != qf.sha256:
                self.event(kind="question_file_changed", file=qf.path)
                continue
            self.put(f"{self.workdir}/{qf.path}", qfile.write_answers(text, qf, answers))
            self.answers_written.setdefault(qf.path, {}).update(answers)
            written.append(qf.path)
        self.event(kind="sim_question", gate=gate, files=[f.path for f in plan.question_files], answers=res.answers, problems=res.problems, closing=res.closing_text)
        return router.MSG["answered"].format(paths=", ".join(f"`{p}`" for p in written) or "the question file")

    def handle_review(self, plan: workflow.Plan, msg: str) -> str | None:
        """Review the requested stage and, with scope B, the earlier unapproved artifacts (gate-router.md 4.4)."""
        R = plan.stage
        gate = router.APPROVAL_GATE[R]
        docs = self.doc_files()
        self.tracker.gate_compliance(R, compliance.stage_items(R, self.read_text, docs, self.tracker))
        if plan.auto:
            self.event(kind="auto_approve", gate=gate, reason="review round limit")
            return self.tracker.complete_review(plan, "approve", router.MSG["approve"], "auto")
        rounds = self.tracker.stages[R].counters["review_rounds"]
        items: list[dict] = []
        changes: list[str] = []
        decision, kind = "approve", "script"
        if plan.script_re:
            problems = router.check_reverse_engineering(self.read_text(router.RE_ANALYSIS))
            self.event(kind="re_check", gate=gate, round=rounds + 1, problems=problems)
            items += [{"stage": "RE", "source": "script", "text": p} for p in problems]
            changes += problems
        # structure of the requested stage and of the earlier stages in scope: missing artifacts or required
        # sections are sent back by script, whatever the simulator decides (it reviews contradictions only)
        for st in [*plan.scope, R]:
            if st == "RE":
                continue
            problems = compliance.structure_problems(st, self.read_text, docs, self.tracker)
            if problems:
                self.event(kind="structure_check", gate=gate, stage=st, round=rounds + 1, problems=problems)
            items += [{"stage": st, "source": "script", "text": p} for p in problems]
            changes += problems
        if plan.simulator:
            kind = "simulator"
            artifacts = router.stage_artifacts(R, docs)
            earlier = [a for st in plan.scope for a in router.stage_artifacts(st, docs)]
            diff_path = None
            if R in ("CG", "BT"):
                diff_path = f"{REVIEW_DIR}/{gate}-round{rounds + 1}.diff"
                self.put(diff_path, self.code_patch())
            res = self.simulator().approval_gate(gate, router.STAGE_NAMES[R], artifacts, diff_path, msg, earlier_artifacts=earlier)
            self.event(kind="sim_review", gate=gate, decision=res.decision, message=res.review_message, artifacts=artifacts, earlier=earlier, problems=res.problems, closing=res.closing_text)
            if res.decision == "request_changes":
                for c in res.items:
                    items.append({"stage": router.doc_stage(c.get("artifact_path", "")) or ("CG" if not str(c.get("artifact_path", "")).startswith(router.DOCS) else None), "source": "simulator", **c})
                changes = [line[2:] if line.startswith("- ") else line for line in (res.review_message or "").splitlines()[1:]] + changes
        if changes:
            decision = "request_changes"
            message = "Request Changes:\n" + "\n".join(f"- {c}" for c in changes)
        else:
            message = router.MSG["approve"]
        return self.tracker.complete_review(plan, decision, message, kind, items)

    # --------------------------------------------------------- UAT

    def task_image(self) -> str:
        """The rollout's task image, resolved like ``rllm.eval._resolution._resolve_image`` (without building):
        the image rLLM built from the task's Dockerfile, else the configured ``environment.docker_image``."""
        if any((d / "environment" / "Dockerfile").is_file() for d in (self.task_dir, Path(self.task.dataset_dir))):
            return uat.task_image(str(self.task.id))
        return (self.task.metadata.get("environment") or {}).get("docker_image", "python:3.11-slim")

    def run_uat(self, label: str) -> dict:
        patch = self.code_patch()
        self.uat_tested = hashlib.sha256(patch.encode()).hexdigest()
        for attempt in range(2):
            r = uat.run_uat(
                image=self.task_image(),
                tests=self.task_dir / "tests",
                patch=patch,
                workdir=self.workdir,
                log_dir=self.log_dir / "uat" / (label if attempt == 0 else f"{label}-retry"),
                level=self.h.uat_level,
            )
            if not r.get("infra_error"):
                break
            self.event(kind="uat_infra_error", label=label, attempt=attempt, error=(r.get("error") or "")[:500])
        self.uat_rounds.append({"label": label, **{k: r.get(k) for k in ("passed", "reward", "f2p_failed", "p2p_failed", "error", "infra_error", "seconds")}})
        self.event(kind="uat", label=label, passed=r["passed"], f2p_failed=r["f2p_failed"][:50], p2p_failed=r["p2p_failed"][:50], error=r["error"])
        return r

    def rollback_docs(self, keep: str) -> list[str]:
        """Undo every change under aidlc-docs/ since the acceptance base except ``keep`` (construction/uat.md):
        changed and deleted files are restored, new files removed. Returns the paths rolled back."""
        out = self.sg(f"diff --name-status --no-renames {self.uat_base} HEAD -- aidlc-docs")
        restore, remove = [], []
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) < 2 or parts[-1] == keep:
                continue
            (remove if parts[0].startswith("A") else restore).append(parts[-1])
        if not restore and not remove:
            return []
        wd = shlex.quote(self.workdir)
        if remove:
            self.sh(f"cd {wd} && rm -f -- {' '.join(shlex.quote(p) for p in remove)}")
        if restore:
            self.sg(f"checkout {self.uat_base} -- {' '.join(shlex.quote(p) for p in restore)}")
        # the rollback is the orchestrator's change, not the next turn's
        self.sg("add -A", timeout=1800)
        self.sg("commit -q --allow-empty -m uat-rollback", timeout=1800)
        return sorted(restore + remove)

    def uat_turn(self, n: int, turn: dict, changes: list[tuple[str, str]], new_binaries: set[str]) -> str | None:
        """An agent turn during acceptance (``workflow.Tracker.uat_turn``); returns the reply, None to end."""
        obs = workflow.Observation(
            turn=n,
            end_type=turn["end_type"],
            message=turn.get("message") or "",
            commands=turn.get("commands", []),
            changes=router.classify_changes(changes, new_binaries),
        )
        file = router.acceptance_file(self.tracker.uat_k)
        rolled, present, problems, code_changed = [], False, [], False
        if obs.end_type not in workflow.RESOURCE_ENDS:
            rolled = self.rollback_docs(keep=file)
            text = self.read_text(file)
            present = text is not None
            problems = compliance.acceptance_problems(text) if present else []
            code_changed = hashlib.sha256(self.code_patch().encode()).hexdigest() != self.uat_tested
            if rolled:
                self.event(kind="uat_rollback", turn=n, round=self.tracker.uat_k, paths=rolled)
        plan = self.tracker.uat_turn(obs, rolled, present, problems, code_changed)
        if plan.action == "uat":
            out = self.uat_run(plan)
        else:
            out = self.tracker.complete_reply(plan)
        self.write_record()
        return out

    def uat_run(self, plan: workflow.Plan) -> str | None:
        r = self.run_uat(f"round{len(self.uat_rounds)}")
        # an acceptance run that could not execute (twice) is never sent to the agent as a failure
        out = self.tracker.complete_uat(plan, bool(r.get("passed")), r.get("feedback"), infra_error=bool(r.get("infra_error")))
        if out is not None:
            # the next round starts from here: what the agent submitted (its acceptance file included) is fixed
            self.uat_base = self.sg("rev-parse HEAD").strip()
        return out

    # --------------------------------------------------------- main loop

    def workflow_turn(self, n: int, turn: dict, changes: list[tuple[str, str]], new_binaries: set[str], audit_ok: bool | None) -> str | None:
        """One turn of the workflow state machine (gate-router.md 7.1); returns the reply, None to end."""
        if self.tracker.uat_k > 0:
            return self.uat_turn(n, turn, changes, new_binaries)
        msg = turn.get("message") or ""
        obs = workflow.Observation(
            turn=n,
            end_type=turn["end_type"],
            message=msg,
            commands=turn.get("commands", []),
            changes=router.classify_changes(changes, new_binaries),
            audit_ok=audit_ok,
        )
        if obs.end_type not in workflow.RESOURCE_ENDS:
            changed_docs = [p for st, p in changes if p.startswith(router.DOCS) and st != "D"]
            docs = self.doc_files()
            obs.questions = router.find_questions(changed_docs, msg, self.read_text, docs, self.answers_written)
            obs.missing_named = router.missing_named_docs(msg, docs)
        plan = self.tracker.begin(obs, judge=self.judge)
        if plan.reply_type in ("question_malformed", "question_misplaced") and obs.questions:
            # keep the rejected files, to check the question file rules against real cases
            for path in obs.questions.rejected_paths:
                text = self.read_text(path)
                if text:
                    dest = self.log_dir / "rejected" / f"turn{n}-{path.replace('/', '__')}"
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(text, encoding="utf-8")
        if plan.action == "answer":
            out = self.tracker.complete_answer(plan, self.handle_question(plan, msg))
        elif plan.action == "review":
            out = self.handle_review(plan, msg)
        elif plan.action == "uat":
            out = self.uat_run(plan)
        else:
            out = self.tracker.complete_reply(plan)
        self.write_record()
        return out

    def write_record(self) -> None:
        rec = self.tracker.records[-1]
        path = self.log_dir / "records" / f"turn-{rec['turn']}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        self.event(kind="record", turn=rec["turn"], expected=rec["expected_stage"], actual=rec["actual_stage"], reply=rec["reply"]["type"], deviations=rec["deviations"], end=rec["end_reason"])

    def run(self) -> Episode | None:
        t0 = time.time()
        # rLLM's agent limit (train config -> task.toml -> env, capped by the rollout budget less the verifier's share,
        # rllm/timeouts.py) bounds the whole agent flow: agent turns, simulator, judge and UAT
        budget = agent_timeout_for(self.task, self.config)
        deadline = t0 + budget
        termination = None
        try:
            env_vars = self.setup()
            self.start_runner(env_vars)
            self.event(kind="start", condition=self.cond, budget=budget, base=self.base, max_steps=self.h.max_iterations)
            n, probe_nudges = 0, 0
            while True:
                n += 1
                turn_start = time.time()
                turn = self.wait_turn(n, deadline)
                self.agent_seconds += time.time() - turn_start
                if turn is None:
                    termination = "agent_timeout"
                    self.event(kind="timeout", which=termination, agent_seconds=self.agent_seconds)
                    self.sh(f"kill -TERM -$(cat {ORCH}/runner.pid) 2>/dev/null; pkill -f '[a]idlc_runner.py'; true")
                    if self.workflow:
                        self.tracker.complete_reply(self.tracker.begin(workflow.Observation(turn=n, end_type="timeout")))
                        self.write_record()
                    break
                changes, new_binaries = self.snapshot(n)
                # during acceptance audit.md is frozen (rolled back with the other documents), not appended to
                audit_ok = self.check_audit(changes) if self.tracker.uat_k == 0 else None
                self.event(
                    kind="turn",
                    commands=turn.get("commands", []),
                    turn=n,
                    end_type=turn["end_type"],
                    steps=turn.get("steps_used"),
                    seconds=turn.get("seconds"),
                    prompt_tokens=turn.get("step_prompt_tokens"),
                    error=turn.get("error"),
                    message=turn.get("message", "")[:20000],
                    changes=changes[:300],
                    n_changes=len(changes),
                )
                if not self.workflow:
                    problem = self.probe_answers_problem() if self.cond == "probe" else None
                    if problem and probe_nudges < 2 and turn["end_type"] in ("finish", "message"):
                        probe_nudges += 1
                        out = f"{PROBE_ANSWERS} {problem}. Write the file with the file editor tool (one entry per question id), check that it parses as JSON, then finish."
                        self.event(kind="reply", turn=n, message=out)
                        self.reply(n, out)
                        continue
                    termination = turn["end_type"]
                    self.reply(n, None)
                    break
                out = self.workflow_turn(n, turn, changes, new_binaries, audit_ok)
                if out is None:
                    termination = self.tracker.end_reason
                    self.reply(n, None)
                    break
                if self.h.max_turns and n >= self.h.max_turns:
                    termination = "turn_cap"
                    self.event(kind="turn_cap", turn=n, unsent_reply=out[:20000])
                    self.reply(n, None)
                    break
                self.event(kind="reply", turn=n, message=out)
                self.reply(n, out)
        except Exception as e:  # noqa: BLE001 - logged; the verifier still grades the repository
            logger.exception("aidlc orchestrator failed for %s", self.iid)
            self.event(kind="orchestrator_error", error=f"{type(e).__name__}: {e}")
            termination = termination or "orchestrator_error"
            try:
                self.sh(f"touch {IPC}/stop; pkill -f '[a]idlc_runner.py'; true")
            except Exception:  # noqa: BLE001
                pass
        finally:
            self.finish(termination, t0)
        # the trajectory stays empty: the engine fills it from the gateway traces
        return Episode(
            task=self.task.metadata,
            trajectories=[Trajectory(name=self.h.name, steps=[])],
            termination_reason=TERMINATIONS.get(termination or ""),
            metrics=self.episode_metrics(),
        )

    def episode_metrics(self) -> dict[str, float]:
        """Numeric workflow measures of the rollout (``aidlc/*``), logged by the trainer as batch means."""
        try:
            return rollout_metrics(self.log_dir, self.summary, self.h.atoms_dir)
        except Exception as e:  # noqa: BLE001 - measures are for logging; a failure must not lose the rollout
            self.event(kind="metrics_error", error=f"{type(e).__name__}: {e}")
            return {}

    def probe_answers_problem(self) -> str | None:
        text = self.read_text(PROBE_ANSWERS)
        if text is None:
            return "does not exist"
        try:
            answers = json.loads(text)["answers"]
            if not isinstance(answers, list) or not answers:
                return "has no answers"
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            return f"is not valid ({type(e).__name__}: {str(e)[:200]})"
        return None

    def finish(self, termination: str | None, t0: float) -> None:
        try:
            # wait for the runner to write done.json (it got a stop reply)
            for _ in range(30):
                if self.sh(f"test -f {IPC}/done.json && echo y || ({RUNNER_ALIVE} && echo n || echo y)").strip() == "y":
                    break
                time.sleep(2)
            self.sh("pkill -f '[a]idlc_runner.py'; true")
            self.snapshot(10_000)
            (self.log_dir / "final.patch").write_text(self.code_patch(), encoding="utf-8")
            if self.workflow:
                try:
                    docs = self.doc_files()
                    self.tracker.end_compliance({st: compliance.stage_items(st, self.read_text, docs, self.tracker) for st in workflow.APPROVAL_STAGES})
                except Exception as e:  # noqa: BLE001 - the summary is still written
                    self.event(kind="end_compliance_error", error=f"{type(e).__name__}: {e}")
                tar_b64 = self.sh(f"cd {shlex.quote(self.workdir)} && if [ -d aidlc-docs ]; then tar czf - aidlc-docs | base64 -w0; fi", timeout=300)
                if tar_b64.strip():
                    (self.log_dir / "aidlc-docs.tar.gz").write_bytes(base64.b64decode(tar_b64.strip()))
                self.sh(f"rm -rf {shlex.quote(self.workdir)}/aidlc-docs")
            if self.cond == "probe":
                answers = self.read_text(PROBE_ANSWERS)
                if answers is not None:
                    (self.log_dir / "answers.json").write_text(answers, encoding="utf-8")
                # the probe only reads the repository; whatever it changed is recorded above and undone
                self.sg(f"reset -q --hard {self.base}", timeout=900)
                self.sg("clean -fdq", timeout=900)
            if termination == "context_exceeded" and self.h.context_overflow == "fail":
                # the run overflowed the model context: scored as failed. The patch so far is kept above for
                # analysis; the repository goes back to the base commit so the verifier grades it unresolved.
                self.sg(f"reset -q --hard {self.base}", timeout=900)
                self.sg("clean -fdq", timeout=900)
                self.event(kind="scored_as_failure", reason="context_exceeded")
            conv_b64 = self.sh(f"if [ -f {IPC}/conversation.jsonl.gz ]; then base64 -w0 {IPC}/conversation.jsonl.gz; fi", timeout=300)
            if conv_b64.strip():
                (self.log_dir / "conversation.jsonl.gz").write_bytes(base64.b64decode(conv_b64.strip()))
            runner_log = self.sh(f"tail -c 20000 {ORCH}/runner.log 2>/dev/null")
            (self.log_dir / "runner.log").write_text(runner_log, encoding="utf-8")
            self.sh(f"rm -rf {RULES_TARGET} {ORCH}; true")
        except Exception as e:  # noqa: BLE001
            self.event(kind="finish_error", error=f"{type(e).__name__}: {e}")
        if self.sim is not None:
            self.sim.save_transcript()
        self.summary.update(
            {
                "termination": termination,
                "agent_seconds": round(self.agent_seconds, 1),
                "wall_seconds": round(time.time() - t0, 1),
                "audit_overwrites": self.audit_overwrites,
                "uat_rounds": self.uat_rounds,
                "workflow": self.tracker.summary() if self.workflow else None,
                "simulator_usage": self.sim.usage if self.sim else None,
            }
        )
        (self.log_dir / "summary.json").write_text(json.dumps(self.summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def task_condition(atoms_dir: str, task_id: str) -> str:
    """The condition a task's atoms.json names (``summary.condition``: c6 with hidden atoms, c2 without)."""
    cond = json.loads((Path(atoms_dir) / task_id / "atoms.json").read_text(encoding="utf-8"))["summary"]["condition"]
    if cond not in ("c2", "c6"):
        raise ValueError(f"{task_id}: atoms.json names condition {cond!r}")
    return cond


def rollout_metrics(log_dir: Path, summary: dict, atoms_dir: str) -> dict[str, float]:
    """Workflow measures of one rollout from its logs (the same definitions as ``analysis/analyze.py``)."""
    from .analysis.analyze import process_measures, recovery, workflow_compliance
    from .common import read_jsonl

    out: dict[str, float] = {"aidlc/c6": float(summary.get("condition") == "c6")}
    wf = summary.get("workflow")
    if not wf:
        return out
    items = workflow_compliance(log_dir, wf)
    out["aidlc/compliance"] = sum(items.values()) / len(items)
    out["aidlc/stages_approved"] = items["stages_approved"]
    if "multi_stage_turn" in items:
        # share of the workflow turns that worked on more than one stage (lower is better)
        out["aidlc/multi_stage_turn"] = 1.0 - items["multi_stage_turn"]
    out.update({f"aidlc/{k}": v for k, v in process_measures(wf).items()})
    out["aidlc/deviations"] = float(sum(s["deviation"] != "none" for s in wf["stages"].values()))
    ledger = read_jsonl(log_dir / "ledger.jsonl")
    out["aidlc/questions"] = float(sum(1 for r in ledger if r.get("disclosure_path") == "question"))
    if summary.get("condition") == "c6":
        rec = recovery(summary["instance_id"], ledger, Path(atoms_dir))
        if rec["hidden"]:
            out["aidlc/recovery"] = len(rec["disclosed"]) / len(rec["hidden"])
    return out


def instruction_with_spec(instruction: str, spec: str) -> str:
    """The task instruction with its spec block (``<pr_description>`` in SWE-bench Pro, ``<task_description>`` in
    SWE-feat) replaced by ``spec``."""
    for tag in ("pr_description", "task_description"):
        new, n = re.subn(rf"<{tag}>.*?</{tag}>", lambda _, t=tag: f"<{t}>\n\n{spec.strip()}\n\n</{t}>", instruction, count=1, flags=re.S)
        if n == 1:
            return new
    raise ValueError("instruction has no <pr_description> or <task_description> block")
