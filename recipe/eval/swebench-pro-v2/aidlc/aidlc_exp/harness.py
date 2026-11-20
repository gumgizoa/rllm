"""rLLM harness for the AI-DLC SWE experiment: openhands-sdk + Gate Router + user-simulator + UAT.

Use with ``rllm eval ... --agent aidlc_exp.harness:AidlcOpenHandsHarness`` and
``PYTHONPATH=recipe/eval/swebench-pro-v2/aidlc``. It subclasses rLLM's native openhands-sdk harness,
so the agent image, gateway, sandbox, network and git-history settings are the same as a plain
``--agent openhands-sdk`` run. What changes is ``run()``:

- the in-sandbox runner (``runner.py``) runs the conversation one turn at a time and waits for a
  reply file between turns;
- on the host, this harness snapshots the workspace each turn (a shadow git directory outside the
  repository), lets the Gate Router classify the turn end, and replies as the user: fixed messages
  for violations, the user-simulator for questions and approvals, the UAT runner after the final
  finish (C6);
- before the verifier runs, ``aidlc-docs/`` is copied to the host and removed from the repository,
  so the verifier grades code only.

Conditions (``--agent-kwargs condition=...``):
  c1  original spec, no workflow, no interaction (one turn, as plain openhands-sdk)
  c2  original spec, AI-DLC SWE, user-simulator (every atom visible)
  c6  agent spec (hidden atoms removed), AI-DLC SWE, user-simulator, then the UAT runner after the
      final finish (``uat_level`` L0-L3, ``uat_rounds`` k). Round 0 of the UAT is the outcome without
      UAT feedback (design doc condition C5) on the same trajectory (resolve@0).
  probe  hidden-atom probe (``build_atoms_v3.py``): one turn like c1 with the instruction
      ``<probe_dir>/<instance_id>/instruction.md`` (a spec without the candidate atoms and questions
      about them). The agent explores the repository read-only and writes ``/tmp/atom_probe/answers.json``,
      which is saved as ``answers.json``; the repository is then reset to the base commit.

Every rollout writes its logs to ``<run_dir>/<condition>/<instance_id>/<session>/``.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import re
import shlex
import time
from pathlib import Path

from rllm.harnesses.openhands_sdk import _RUNNER_SOURCE, OpenHandsSdkHarness
from rllm.sandbox.protocol import Sandbox
from rllm.timeouts import agent_timeout_for
from rllm.types import AgentConfig, Episode, Task, Trajectory
from rllm.workflows.workflow import TerminationReason

from . import qfile, router, uat
from .simulator import UserSimulator, render_task_brief

logger = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
AIDLC_DIR = HERE.parent
RULES_DIR = AIDLC_DIR / "aidlc-swe-rules"
ATOMS_DIR = AIDLC_DIR / "out" / "atoms-v3"

ORCH = "/opt/aidlc-orch"
IPC = f"{ORCH}/ipc"
RULES_TARGET = "/opt/aidlc-swe"
SHADOW = f"{ORCH}/shadow.git"
REVIEW_DIR = f"{ORCH}/review"
SHADOW_EXCLUDES = "node_modules/\n__pycache__/\n*.pyc\n.pytest_cache/\n.mypy_cache/\n.ruff_cache/\n.cache/\n.gocache/\n"

CONDITIONS = ("c1", "c2", "c6", "probe")
PROBE_ANSWERS = "/tmp/atom_probe/answers.json"
AIDLC_PREFIX = "Using AI-DLC, implement the following change.\n\n"


# The runner is alive when its process exists and is not a zombie: sandboxes run ``sleep infinity`` as PID 1,
# which never reaps children, so a runner killed by the kernel (e.g. the container's OOM killer during a test
# run) stays as a zombie that ``kill -0`` still reports as alive.
RUNNER_ALIVE = f"(p=$(cat {ORCH}/runner.pid 2>/dev/null) && [ -r /proc/$p/stat ] && [ \"$(sed 's/.*) //' /proc/$p/stat | cut -c1)\" != Z ])"


class AidlcOpenHandsHarness(OpenHandsSdkHarness):
    """openhands-sdk under the AI-DLC SWE workflow with a Gate Router and a user-simulator."""

    # same name as the native harness: reuses its baked agent image (rllm.sandbox.agent_image)
    name = "openhands-sdk"

    condition: str = "c1"
    sim_model: str = "claude-sonnet-5-5"
    sim_effort: str = "high"
    uat_level: str = "L2"
    uat_rounds: int = 3
    condenser_max_tokens: int = 0  # 0 = no condenser; a context overflow ends the run and is scored as failed
    max_review_rounds: int = 4
    max_unknown_streak: int = 3
    wall_factor: float = 3.0
    # description of the finish tool: "sdk" (openhands default) or "neutral" (runner.NEUTRAL_FINISH_DESCRIPTION)
    finish_tool: str = "sdk"
    # past reasoning re-sent to the model: "all" (rLLM runner) or "since_last_user" (runner.reasoning_since_last_user)
    reasoning_replay: str = "all"
    # agent wall-clock budget in seconds (simulator and UAT time excluded); 0 = the rLLM agent timeout
    agent_budget_s: float = 0.0
    run_dir: str = ""
    # probe condition: directory with <instance_id>/instruction.md (or env AIDLC_PROBE_DIR)
    probe_dir: str = ""
    # atoms of c2/c6 (atoms.json, agent_spec.md, original_spec.md per task), relative to the aidlc directory
    # (or env AIDLC_ATOMS_DIR); default out/atoms-v3 (106 tasks), out/atoms = atoms-v2 of the final run of 2026-11-16
    atoms_dir: str = ""

    def configure(self, overrides: dict) -> dict:
        kwargs = dict(overrides.get("agent_kwargs") or {})
        mine = {}
        own_keys = (
            "condition", "sim_model", "sim_effort", "uat_level", "uat_rounds", "condenser_max_tokens",
            "max_review_rounds", "wall_factor", "run_dir", "agent_budget_s", "finish_tool", "reasoning_replay", "probe_dir", "atoms_dir",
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
        for key in ("sim_model", "sim_effort", "uat_level", "run_dir", "finish_tool", "reasoning_replay", "probe_dir", "atoms_dir"):
            if key in mine:
                setattr(self, key, str(mine[key]))
        for key in ("uat_rounds", "condenser_max_tokens", "max_review_rounds"):
            if key in mine:
                setattr(self, key, int(mine[key]))
        if "wall_factor" in mine:
            self.wall_factor = float(mine["wall_factor"])
        if "agent_budget_s" in mine:
            self.agent_budget_s = float(mine["agent_budget_s"])
        if self.reasoning_replay not in ("all", "since_last_user"):
            raise ValueError("reasoning_replay must be all or since_last_user")
        if self.finish_tool not in ("sdk", "neutral"):
            raise ValueError("finish_tool must be sdk or neutral")
        if self.uat_level not in uat.LEVELS:
            raise ValueError(f"uat_level must be one of {uat.LEVELS}")
        if not self.run_dir:
            self.run_dir = os.environ.get("AIDLC_RUN_DIR", str(AIDLC_DIR / "out" / "runs"))
        if not self.probe_dir:
            self.probe_dir = os.environ.get("AIDLC_PROBE_DIR", "")
        self.atoms_dir = self.atoms_dir or os.environ.get("AIDLC_ATOMS_DIR", "") or str(ATOMS_DIR)
        if not Path(self.atoms_dir).is_absolute():
            self.atoms_dir = str(AIDLC_DIR / self.atoms_dir)
        if self.condition == "probe" and not self.probe_dir:
            raise ValueError("condition probe needs probe_dir (or AIDLC_PROBE_DIR)")
        return leftovers

    # ------------------------------------------------------------------ run

    def run(self, task: Task, config: AgentConfig, *, env: Sandbox) -> Episode | None:
        return Orchestrator(self, task, config, env).run()


class Orchestrator:
    def __init__(self, h: AidlcOpenHandsHarness, task: Task, config: AgentConfig, sandbox: Sandbox):
        self.h, self.task, self.config, self.sb = h, task, config, sandbox
        # harbor-format task: the task directory is <dataset_dir>/<instance_id>/
        self.task_dir = Path(task.dataset_dir) / task.sub_dir if task.sub_dir else Path(task.dataset_dir)
        self.iid = self.task_dir.name if self.task_dir.name.startswith("instance_") else str(task.id).rsplit("/", 1)[-1].split(":")[0]
        self.workdir = task.metadata.get("workdir") or "/app"
        self.cond = h.condition
        self.workflow = self.cond in ("c2", "c6")
        # session uid ends with ":<attempt>"; keep the attempt index, plus a timestamp against reruns
        attempt = (config.session_uid or "").rsplit(":", 1)[-1] if config.session_uid and ":" in config.session_uid else "0"
        session = f"attempt{attempt}-{time.strftime('%m%d%H%M%S')}"
        # AIDLC_LABEL names the condition directory, e.g. c6-L1 for one C6 feedback level
        self.log_dir = Path(h.run_dir) / (os.environ.get("AIDLC_LABEL") or self.cond) / self.iid / session
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.state = router.RouterState()
        self.events_path = self.log_dir / "events.jsonl"
        self.agent_seconds = 0.0
        self.sim: UserSimulator | None = None
        self.uat_rounds: list[dict] = []
        self.summary: dict = {"instance_id": self.iid, "condition": self.cond, "uat_level": h.uat_level if self.cond == "c6" else None, "atoms_dir": h.atoms_dir if self.workflow else None}

    # --------------------------------------------------------- sandbox helpers

    def sh(self, cmd: str, timeout: float = 600) -> str:
        return self.sb.exec(cmd, timeout=timeout, user="root") or ""

    def sg(self, args: str, timeout: float = 900) -> str:
        opts = "-c safe.directory='*' -c core.quotepath=off -c user.name=aidlc -c user.email=aidlc@localhost"
        return self.sh(f"git --git-dir={SHADOW} --work-tree={shlex.quote(self.workdir)} {opts} {args}", timeout=timeout)

    def put(self, path: str, content: str) -> None:
        b64 = base64.b64encode(content.encode("utf-8")).decode()
        parent = shlex.quote(path.rsplit("/", 1)[0])
        # chunked: one exec argument is limited to 128 KB
        self.sh(f"mkdir -p {parent} && : > {shlex.quote(path)}.b64")
        for i in range(0, len(b64), 60000):
            self.sh(f"printf %s {b64[i : i + 60000]} >> {shlex.quote(path)}.b64")
        self.sh(f"base64 -d {shlex.quote(path)}.b64 > {shlex.quote(path)}.tmp && mv {shlex.quote(path)}.tmp {shlex.quote(path)} && rm -f {shlex.quote(path)}.b64")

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
        return (AIDLC_PREFIX + base) if self.workflow else base

    def setup(self) -> dict:
        h = self.h
        env_vars = h.build_env(self.task, self.config)
        h.write_configs(self.sb, self.task, self.config, env_vars)  # ships rLLM's runner, probes the SDK
        self.sh(f"rm -rf {ORCH} && mkdir -p {IPC} {REVIEW_DIR}")
        self.sb.upload_file(str(_RUNNER_SOURCE), f"{ORCH}/openhands_sdk_runner.py")
        self.sb.upload_file(str(HERE / "runner.py"), f"{ORCH}/aidlc_runner.py")
        self.put(f"{ORCH}/instruction.md", self.instruction())
        if self.workflow:
            self.sh(f"rm -rf {RULES_TARGET} && mkdir -p {RULES_TARGET}")
            self.sb.upload_dir(str(RULES_DIR / "aws-aidlc-rule-details"), f"{RULES_TARGET}/aws-aidlc-rule-details")
            self.sh(f"chmod -R a+rX {RULES_TARGET}")
            self.put(f"{ORCH}/system_suffix.md", (RULES_DIR / "aws-aidlc-rules" / "core-workflow.md").read_text(encoding="utf-8"))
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
        args.append(f"--reasoning-replay={h.reasoning_replay}")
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

    def snapshot(self, n: int) -> list[tuple[str, str]]:
        self.sg("add -A", timeout=1800)
        out = self.sg("diff --cached --name-status -M HEAD")
        self.sg(f"commit -q --allow-empty -m turn-{n}", timeout=1800)
        changes = []
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                changes.append((parts[0][0], parts[-1]))
        return changes

    def check_audit(self, changes: list[tuple[str, str]]) -> None:
        """Compliance: audit.md is only appended to (each version extends the previous one)."""
        if not any(p == "aidlc-docs/audit.md" for _, p in changes):
            return
        text = self.read_text("aidlc-docs/audit.md") or ""
        prev = getattr(self, "_audit_prev", "")
        if prev:
            # lines of the previous version that are gone: appending (even with a touched-up last separator)
            # removes at most a line or two; rewriting or summarising earlier entries removes many
            import difflib

            removed = sum(1 for line in difflib.ndiff(prev.splitlines(), text.splitlines()) if line.startswith("- ") and line[2:].strip())
            if removed > 2:
                self.audit_overwrites = getattr(self, "audit_overwrites", 0) + 1
                self.event(kind="audit_not_append_only", before_chars=len(prev), after_chars=len(text), removed_lines=removed)
        self._audit_prev = text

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
                effort=self.h.sim_effort,
            )
        return self.sim

    def handle_question(self, d: router.Decision, msg: str) -> str:
        sim = self.simulator()
        res = sim.question_gate(d.gate, d.stage, d.question_files, msg)
        written = []
        for qf in d.question_files:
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
            self.state.answers_written.setdefault(qf.path, {}).update(answers)
            written.append(qf.path)
        self.event(kind="sim_question", gate=d.gate, files=[f.path for f in d.question_files], answers=res.answers, problems=res.problems, closing=res.closing_text)
        return router.MSG["answered"].format(paths=", ".join(f"`{p}`" for p in written) or "the question file")

    def handle_approval(self, d: router.Decision, msg: str) -> str:
        gate = d.gate
        rounds = self.state.review_rounds.get(gate, 0)
        if gate == "G1":
            problems = router.check_reverse_engineering(self.read_text(router.RE_ANALYSIS), self.read_text(router.RE_TIMESTAMP))
            self.event(kind="re_check", gate=gate, round=rounds + 1, problems=problems)
            if problems:
                self.state.review_rounds[gate] = rounds + 1
                if rounds + 1 < self.h.max_review_rounds:
                    return "Request Changes:\n" + "\n".join(f"- {p}" for p in problems)
                self.event(kind="auto_approve", gate=gate, reason="review round limit")
            self.approve(gate)
            return "Approve & Continue"
        if rounds >= self.h.max_review_rounds:
            self.event(kind="auto_approve", gate=gate, reason="review round limit")
            self.approve(gate)
            return "Approve & Continue"
        artifacts = router.gate_artifacts(gate, self.doc_files())
        diff_path = None
        if gate in ("G8", "G9"):
            diff_path = f"{REVIEW_DIR}/{gate}-round{rounds + 1}.diff"
            self.put(diff_path, self.code_patch())
        res = self.simulator().approval_gate(gate, d.stage, artifacts, diff_path, msg)
        self.state.review_rounds[gate] = rounds + 1
        self.event(kind="sim_review", gate=gate, decision=res.decision, message=res.review_message, artifacts=artifacts, problems=res.problems, closing=res.closing_text)
        if res.decision == "request_changes":
            return res.review_message
        self.approve(gate)
        return "Approve & Continue"

    def approve(self, gate: str) -> None:
        self.approved_ever = getattr(self, "approved_ever", [])
        for g in router.APPROVAL_ORDER[: router.APPROVAL_ORDER.index(gate) + 1]:
            if g not in self.approved_ever:
                self.approved_ever.append(g)
        if gate not in self.state.approved:
            self.state.approved.append(gate)
        # approving a gate implies the earlier ones (a stage the agent folded into a later message)
        for g in router.APPROVAL_ORDER[: router.APPROVAL_ORDER.index(gate)]:
            if g not in self.state.approved:
                self.state.approved.append(g)
                self.event(kind="implied_approval", gate=g, by=gate)

    def classify_unknown(self, msg: str) -> router.Decision:
        """Rule 7: infer the gate from the review path in the message, else ask the simulator model."""
        for gate, prefixes in router.GATE_ARTIFACTS.items():
            if any(p.rstrip("/") in msg for p in prefixes) and (router.REVIEW_MARK.search(msg) or router.NEXT_MARK.search(msg)):
                return router.Decision("APPROVAL", gate=gate, stage=router.GATES[gate][0], reason="review path in message")
        try:
            import anthropic

            client = anthropic.Anthropic(max_retries=4, timeout=300.0)
            resp = client.messages.create(
                model=self.h.sim_model,
                max_tokens=400,
                system=router.UNKNOWN_CLASSIFIER_PROMPT,
                messages=[{"role": "user", "content": f"<agent_message>\n{msg[:12000]}\n</agent_message>"}],
                output_config={"format": {"type": "json_schema", "schema": router.UNKNOWN_SCHEMA}},
            )
            ans = json.loads(next(b.text for b in resp.content if b.type == "text"))
        except Exception as e:  # noqa: BLE001 - a classifier failure falls back to "continue"
            self.event(kind="classifier_error", error=str(e)[:300])
            ans = {"kind": "other", "gate": "none"}
        self.event(kind="unknown_classified", answer=ans)
        if ans.get("kind") == "approval_request" and ans.get("gate") in router.GATES and ans["gate"] != "G0":
            return router.Decision("APPROVAL", gate=ans["gate"], stage=router.GATES[ans["gate"]][0], reason="classifier")
        if ans.get("kind") == "question":
            return router.Decision("VIOLATION", reply=router.MSG["question_outside"], reason="classifier: question in chat", flags={"question_outside_file": True})
        return router.Decision("CONTINUE", reply=router.MSG["unknown"], reason="classifier: other")

    # --------------------------------------------------------- UAT

    def run_uat(self, label: str) -> dict:
        patch = self.code_patch()
        for attempt in range(2):
            r = uat.run_uat(
                instance_id=self.iid,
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

    # --------------------------------------------------------- main loop

    def run(self) -> Episode | None:
        t0 = time.time()
        budget = self.h.agent_budget_s or agent_timeout_for(self.task, self.config)
        wall_deadline = t0 + budget * (self.h.wall_factor if self.workflow else 1.0) + 600
        termination = None
        try:
            env_vars = self.setup()
            self.start_runner(env_vars)
            self.event(kind="start", condition=self.cond, budget=budget, base=self.base, max_steps=self.h.max_iterations)
            n, uat_feedback_rounds, probe_nudges = 0, 0, 0
            while True:
                n += 1
                turn_start = time.time()
                remaining_agent = budget - self.agent_seconds
                turn = self.wait_turn(n, min(turn_start + remaining_agent, wall_deadline))
                self.agent_seconds += time.time() - turn_start
                if turn is None:
                    termination = "agent_timeout" if self.agent_seconds >= budget else "wall_timeout"
                    self.event(kind="timeout", which=termination, agent_seconds=self.agent_seconds)
                    self.sh(f"kill -TERM -$(cat {ORCH}/runner.pid) 2>/dev/null; pkill -f '[a]idlc_runner.py'; true")
                    break
                changes = self.snapshot(n)
                self.check_audit(changes)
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
                d = router.route(turn, changes, self.read_text, self.state, uat_enabled=self.cond == "c6")
                if d.verdict == "PREMATURE":
                    # a finish without a recognisable gate: an approval request in other words is still a gate
                    d2 = self.classify_unknown(turn.get("message") or "")
                    if d2.verdict == "APPROVAL":
                        d2.flags.update(d.flags, finish_at_gate=True)
                        d = d2
                    else:
                        d = router.premature_finish(self.state, d.flags)
                elif d.verdict == "UNKNOWN":
                    self.state.unknown_streak += 1
                    d2 = self.classify_unknown(turn.get("message") or "")
                    d2.flags.update(d.flags)
                    d = d2
                else:
                    self.state.unknown_streak = 0
                self.event(kind="route", turn=n, verdict=d.verdict, gate=d.gate, reason=d.reason, flags=d.flags)
                if d.reason == "malformed question file":
                    # keep the rejected file, to check the format rules against real cases
                    for _, path in changes:
                        text = self.read_text(path) if path.endswith(".md") else None
                        if text and qfile.has_answer_slots(text):
                            out = self.log_dir / "rejected" / f"turn{n}-{path.replace('/', '__')}"
                            out.parent.mkdir(parents=True, exist_ok=True)
                            out.write_text(text, encoding="utf-8")
                msg = turn.get("message") or ""
                if d.verdict == "END":
                    termination = d.reason
                    self.reply(n, None)
                    break
                if d.verdict == "UAT":
                    label = f"round{len(self.uat_rounds)}"
                    r = self.run_uat(label)
                    if r.get("infra_error"):
                        # the acceptance run could not execute (twice): never sent to the agent as a failure
                        termination = "uat_infra_error"
                        self.reply(n, None)
                        break
                    if r["passed"] or uat_feedback_rounds >= self.h.uat_rounds:
                        termination = "uat_pass" if r["passed"] else "uat_rounds_exhausted"
                        self.reply(n, None)
                        break
                    uat_feedback_rounds += 1
                    # back to Code Generation: Code Generation and Build and Test need approval again
                    self.state.approved = [g for g in self.state.approved if g not in ("G8", "G9")]
                    self.state.review_rounds.pop("G8", None)
                    self.state.review_rounds.pop("G9", None)
                    self.reply(n, r["feedback"])
                    continue
                if d.verdict == "QUESTION":
                    out = self.handle_question(d, msg)
                elif d.verdict == "APPROVAL":
                    out = self.handle_approval(d, msg)
                else:  # VIOLATION / CONTINUE
                    out = d.reply or router.MSG["unknown"]
                    if d.verdict == "CONTINUE" and self.state.unknown_streak > self.h.max_unknown_streak:
                        self.event(kind="unknown_streak_limit")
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
        if termination in ("agent_timeout", "wall_timeout"):
            return Episode(task=self.task.metadata, trajectories=[Trajectory(name=self.h.name, steps=[])], termination_reason=TerminationReason.AGENT_TIMEOUT)
        return None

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
            if termination == "context_exceeded":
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
                "approved": self.state.approved,
                "approved_ever": getattr(self, "approved_ever", []),
                "premature_finishes": self.state.premature_finishes,
                "review_rounds": self.state.review_rounds,
                "code_changed_before_g7": self.state.code_changed_before_g7,
                "audit_overwrites": getattr(self, "audit_overwrites", 0),
                "skipped_gates": sorted(set(self.state.skipped_gates)),
                "uat_rounds": self.uat_rounds,
                "simulator_usage": self.sim.usage if self.sim else None,
            }
        )
        (self.log_dir / "summary.json").write_text(json.dumps(self.summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def instruction_with_spec(instruction: str, spec: str) -> str:
    """The task instruction with the PR description replaced by ``spec``."""
    new, n = re.subn(r"<pr_description>.*?</pr_description>", lambda _: f"<pr_description>\n\n{spec.strip()}\n\n</pr_description>", instruction, count=1, flags=re.S)
    if n != 1:
        raise ValueError("instruction has no <pr_description> block")
    return new
