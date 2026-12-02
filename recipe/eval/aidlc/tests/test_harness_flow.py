"""The orchestrator's workflow turn with a stubbed sandbox, simulator and judge.

Exercises ``Orchestrator.workflow_turn`` -> ``Tracker`` -> ``handle_question`` / ``handle_review`` and the
per-turn record files, without a container or a model.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from aidlc_exp import harness, router, workflow
from aidlc_exp.simulator import GateResult

QFILE = "aidlc-docs/inception/requirements/requirement-verification-questions.md"
QTEXT = "# Questions\n\n## Question 1\nWhich one?\n\nA) One\n\nB) Two\n\nC) Other (please describe after [Answer]: tag below)\n\n[Answer]: \n"
RE_GOOD = "# Codebase Analysis\n\n" + "\n\n".join(f"## {name}\n- filled in for {name}" for name in router.RE_SECTIONS)
RA_GOOD = "# Requirements\n\n## Design Depths\n- **Application Design**: minimal - small\n- **Functional Design**: minimal - small\n"


def static_judge(payload):
    """A judge that sees what the static signals see: the completion heading and the changed artifacts."""
    stage = router.message_stage(payload["message"])
    act = sorted({c["stage"] for c in payload["changes"] if c["kind"] == "artifact"})
    return workflow.JudgeOutput(act, "approval" if stage else "none", stage, False, False)


class StubSim:
    def __init__(self):
        self.reviews = []

    def question_gate(self, gate, stage, files, msg):
        return GateResult(answers={f.path: {n: "A" for n in f.unanswered()} for f in files}, complete=True)

    def approval_gate(self, gate, stage, artifacts, diff, msg, earlier_artifacts=None):
        self.reviews.append({"gate": gate, "artifacts": artifacts, "earlier": earlier_artifacts})
        return GateResult(review_message="Approve & Continue", decision="approve", complete=True)


@pytest.fixture
def orch(tmp_path):
    def make(on: bool):
        h = harness.AidlcOpenHandsHarness()
        h.intervention = "on" if on else "off"
        o = object.__new__(harness.Orchestrator)
        o.h, o.cond, o.workflow, o.iid, o.workdir = h, "c2", True, "task", "/app"
        o.log_dir = tmp_path / ("on" if on else "off")
        o.log_dir.mkdir()
        o.events_path = o.log_dir / "events.jsonl"
        o.tracker = workflow.Tracker(condition="c2", intervention=on)
        o.answers_written, o.audit_overwrites, o.uat_rounds = {}, 0, []
        o.judge = static_judge
        o.fs = {}
        o.sim = StubSim()
        o.read_text = o.fs.get
        o.doc_files = lambda: sorted(p for p in o.fs if p.startswith("aidlc-docs/") and p.endswith(".md"))
        o.put = lambda path, content: o.fs.__setitem__(path.removeprefix("/app/"), content)
        o.code_patch = lambda: ""
        o.simulator = lambda: o.sim
        return o

    return make


def turn(o, n, msg, changes, end="message"):
    return o.workflow_turn(n, {"end_type": end, "message": msg, "commands": []}, changes, set(), None)


def completion(stage):
    return f"# {router.STAGE_NAMES[stage]} Complete\n\n> **REVIEW REQUIRED**\nx\n\n> **WHAT'S NEXT**\ny"


def test_re_script_review_then_question_answer(orch):
    o = orch(False)
    o.fs[router.RE_ANALYSIS] = "# Codebase Analysis\n\n## Related Packages\n- a\n"
    out = turn(o, 1, completion("RE"), [("A", "aidlc-docs/aidlc-state.md"), ("A", router.RE_ANALYSIS)])
    assert out.startswith("Request Changes:") and "Existing Files" in out
    o.fs[router.RE_ANALYSIS] = RE_GOOD
    assert turn(o, 2, completion("RE"), [("M", router.RE_ANALYSIS)]) == "Approve & Continue"
    o.fs[QFILE] = QTEXT
    out = turn(o, 3, "The questions are ready.", [("A", QFILE)])
    assert out == f"I've filled in the answers in `{QFILE}`."
    assert "[Answer]: A" in o.fs[QFILE] and o.answers_written[QFILE] == {1: "A"}
    rec = json.loads((o.log_dir / "records" / "turn-3.json").read_text())
    assert rec["reply"]["type"] == "answer" and rec["actual_stage"] == "RA"
    assert o.tracker.stages["RE"].compliance["re_sections"]["at_gate"][-1]["value"] == "pass"


def test_scope_b_with_re_script(orch):
    o = orch(False)
    o.fs[router.RE_ANALYSIS] = "# Codebase Analysis\n\n## Related Packages\n- a\n"
    out = turn(o, 1, "I analysed the codebase.", [("A", "aidlc-docs/aidlc-state.md"), ("A", router.RE_ANALYSIS)])
    assert out == router.MSG["continue"]
    o.fs["aidlc-docs/inception/requirements/requirements.md"] = RA_GOOD
    out = turn(o, 2, completion("RA"), [("A", "aidlc-docs/inception/requirements/requirements.md")])
    # the simulator approved RA, the RE script did not: changes requested, tagged with their source
    assert out.startswith("Request Changes:") and "Existing Files" in out
    review = o.tracker.records[-1]["review"]
    assert review["scope"] == ["RE"] and {i["source"] for i in review["items"]} == {"script"}
    assert o.sim.reviews[-1]["earlier"] == [router.RE_ANALYSIS]
    assert o.tracker.stages["RA"].progress == "changes_requested" and o.tracker.stages["RE"].covered_by


def test_skip_fallback_on(orch):
    o = orch(True)
    o.fs["aidlc-docs/inception/requirements/requirements.md"] = "# Requirements\n"
    out = turn(o, 1, completion("RA"), [("A", "aidlc-docs/aidlc-state.md"), ("A", "aidlc-docs/inception/requirements/requirements.md")], end="finish")
    assert out.startswith(router.MSG["finish_warning"]) and "[WORKFLOW] You presented Requirements Analysis, but Reverse Engineering has not been" in out
    assert not o.sim.reviews and o.tracker.stages["RA"].reopened
    events = [json.loads(line) for line in o.events_path.read_text().splitlines()]
    assert events[-1]["kind"] == "record" and events[-1]["reply"] == "skip_fallback"


FD_DIR = "aidlc-docs/construction/main/functional-design/"


def test_missing_artifacts_are_sent_back_even_when_the_simulator_approves(orch):
    """Smoke case: Functional Design presented, its files never written; the simulator found no contradiction."""
    for on in (False, True):
        o = orch(on)
        o.tracker.stages["WD"].progress = "approved"
        for s in ("RE", "RA", "AD"):
            o.tracker.stages[s].progress = "approved"
        out = turn(o, 1, completion("FD"), [])
        assert out.startswith("Request Changes:") and "I can't find the functional design" in out, out
        assert o.sim.reviews, "the simulator still reviews"
        review = o.tracker.records[-1]["review"]
        assert review["decision"] == "request_changes" and {i["source"] for i in review["items"]} == {"script"}
        assert o.tracker.stages["FD"].progress == "changes_requested"
        o.fs[FD_DIR + "functional-design.md"] = "# FD\n\n## Business Rules\n- r\n\n## Business Logic\n- l\n\n## Data Model Changes\nNone - x\n"
        assert turn(o, 2, completion("FD"), [("A", FD_DIR + "functional-design.md")]) == "Approve & Continue"


def test_missing_named_file_reply(orch):
    """Smoke case: the agent says its question file is ready, but the write failed."""
    for on in (False, True):
        o = orch(on)
        msg = "## Question File Ready\n\nFile: `aidlc-docs/construction/main/questions/clarification-question.md`"
        out = turn(o, 1, msg, [])
        assert out == router.MSG["missing_file"].format(paths="`aidlc-docs/construction/main/questions/clarification-question.md`")
        assert o.tracker.records[-1]["reply"]["type"] == "missing_file"


# ------------------------------------------------------------------ acceptance with a real shadow git

ACC1 = "aidlc-docs/construction/acceptance/acceptance-round-1.md"
ACC2 = "aidlc-docs/construction/acceptance/acceptance-round-2.md"
REQ = "aidlc-docs/inception/requirements/requirements.md"
ACC_GOOD = "# Acceptance Round {k}\n\n## Feedback Analysis\n- a\n\n## Decision Changes\nNone\n\n## Code Changes\n- src/a.py\n\n## Test Results\n- pytest: pass\n"


@pytest.fixture
def local_orch(tmp_path, monkeypatch):
    """An orchestrator whose sandbox commands run locally: the shadow git, the rollback and the code patch are real;
    only the acceptance runner is stubbed (``results``: passed flags, one per run)."""
    import hashlib
    import subprocess

    work = tmp_path / "app"
    (work / "src").mkdir(parents=True)
    monkeypatch.setattr(harness, "SHADOW", str(tmp_path / "shadow.git"))
    h = harness.AidlcOpenHandsHarness()
    h.intervention = "on"
    o = object.__new__(harness.Orchestrator)
    o.h, o.cond, o.workflow, o.iid, o.workdir = h, "c6", True, "task", str(work)
    o.log_dir = tmp_path / "log"
    o.log_dir.mkdir()
    o.events_path = o.log_dir / "events.jsonl"
    o.tracker = workflow.Tracker(condition="c6", intervention=True)
    for s in router.STAGES:
        o.tracker.stages[s].progress = "approved"
    o.answers_written, o.audit_overwrites, o.uat_rounds, o.uat_base, o.uat_tested = {}, 0, [], None, None
    o.judge = static_judge
    o.sh = lambda cmd, timeout=600: subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, check=False).stdout
    o.results = []

    def run_uat(label):
        o.uat_tested = hashlib.sha256(o.code_patch().encode()).hexdigest()
        passed = o.results.pop(0)
        o.uat_rounds.append({"label": label, "passed": passed})
        return {"passed": passed, "feedback": None if passed else "Request Changes: acceptance tests failed.\n\n- test_a"}

    o.run_uat = run_uat

    def write(rel, text):
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(text)

    o.write = write
    write("src/a.py", "x = 1\n")
    write("aidlc-docs/audit.md", "# Audit\n")
    write(REQ, "# Requirements\n")
    o.sh(f"git --git-dir={harness.SHADOW} init -q")
    o.sg("add -A")
    o.sg("commit -q --allow-empty -m base")
    o.base = o.sg("rev-parse HEAD").strip()
    return o


def submit(o, n, end="finish"):
    changes, binaries = o.snapshot(n)
    return o.workflow_turn(n, {"end_type": end, "message": "Fixed.", "commands": []}, changes, binaries, None)


def test_acceptance_rollback_and_submissions(local_orch):
    o = local_orch
    o.results = [False, False, True]
    work = o.workdir
    out = submit(o, 1)  # the finish after Build and Test: round 0
    assert out.startswith("Request Changes: acceptance tests failed.") and f"`{ACC1}`" in out and o.tracker.uat_k == 1
    # round 1: code fixed and the acceptance file written, but also documents changed, added and removed
    o.write("src/a.py", "x = 2\n")
    o.write(ACC1, ACC_GOOD.format(k=1))
    o.write(REQ, "# Requirements\n\nchanged during acceptance\n")
    o.write("aidlc-docs/audit.md", "# Audit\n\n## Acceptance - feedback\n")
    o.write("aidlc-docs/construction/acceptance/notes.md", "scratch\n")
    out = submit(o, 2)
    assert out.startswith("[WARNING] During acceptance you may write only") and "This is acceptance round 2." in out
    for p in ("`aidlc-docs/audit.md`", "`aidlc-docs/construction/acceptance/notes.md`", f"`{REQ}`"):
        assert p in out
    assert (Path(work) / REQ).read_text() == "# Requirements\n" and (Path(work) / "aidlc-docs/audit.md").read_text() == "# Audit\n"
    assert not (Path(work) / "aidlc-docs/construction/acceptance/notes.md").exists()
    assert (Path(work) / ACC1).read_text().startswith("# Acceptance Round 1") and (Path(work) / "src/a.py").read_text() == "x = 2\n"
    rec = json.loads((o.log_dir / "records" / "turn-2.json").read_text())
    assert rec["actual_stage"] == "UAT" and rec["uat"]["submitted"] and rec["compliance"]["uat_docs_untouched"] == "fail"
    assert rec["compliance"]["acceptance_sections"] == "pass"
    # the rollback is the orchestrator's commit: the next turn sees only its own changes
    o.write(ACC1, "rewritten\n")  # an earlier round's file is fixed once submitted
    out = submit(o, 3)
    assert out.startswith("[WARNING]") and f"`{ACC1}`" in out and out.endswith(router.MSG["uat_missing_file"].format(file=ACC2))
    assert (Path(work) / ACC1).read_text().startswith("# Acceptance Round 1")
    assert [c[1] for c in o.snapshot(4)[0]] == []  # nothing left over from the rollback
    # the round's file without a code change: not tested
    o.write(ACC2, ACC_GOOD.format(k=2))
    out = submit(o, 5)
    assert out == router.MSG["uat_no_code_change"] and len(o.uat_rounds) == 2
    # a message never submits, even with new code; the third turn in a row without a submission ends the run
    o.write("src/a.py", "x = 3\n")
    assert submit(o, 6, end="message") is None and o.tracker.end_reason == "uat_stalled"
    rec = json.loads((o.log_dir / "records" / "turn-6.json").read_text())
    assert rec["reply"]["type"] == "end" and rec["compliance"]["missing_finish"] == "fail" and len(o.uat_rounds) == 2


def test_acceptance_pass_after_a_fix(local_orch):
    o = local_orch
    o.results = [False, True]
    submit(o, 1)
    o.write("src/a.py", "x = 2\n")
    o.write(ACC1, ACC_GOOD.format(k=1))
    assert submit(o, 2) is None and o.tracker.end_reason == "uat_passed"
    assert [u["passed"] for u in o.uat_rounds] == [False, True]


def test_prompt_options(tmp_path):
    """rules_dir and instruction_prefix: defaults keep the shipped rules and the plain prefix."""
    from types import SimpleNamespace

    h = harness.AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"condition": "c2"}})
    assert h.rules_dir == str(harness.RULES_DIR) and h.max_turns == 0 and h.instruction_prefix == "plain"
    o = object.__new__(harness.Orchestrator)
    o.h, o.cond, o.workflow, o.task = h, "c2", True, SimpleNamespace(instruction="Do X.")
    assert o.instruction() == harness.INSTRUCTION_PREFIXES["plain"] + "\n\nDo X."

    h2 = harness.AidlcOpenHandsHarness()
    h2.configure({"agent_kwargs": {"condition": "c2", "instruction_prefix": "stage_by_stage", "max_turns": 1}})
    o.h = h2
    assert o.instruction().startswith(harness.INSTRUCTION_PREFIXES["stage_by_stage"]) and "Reverse Engineering" in o.instruction()
    assert o.instruction().endswith("\n\nDo X.") and h2.max_turns == 1
    o.workflow, o.cond = False, "c1"
    assert o.instruction() == "Do X."

    with pytest.raises(ValueError, match="instruction_prefix"):
        harness.AidlcOpenHandsHarness().configure({"agent_kwargs": {"condition": "c2", "instruction_prefix": "other"}})
    with pytest.raises(ValueError, match="core-workflow.md"):
        harness.AidlcOpenHandsHarness().configure({"agent_kwargs": {"condition": "c2", "rules_dir": str(tmp_path)}})


def test_config_file_and_run_dir(tmp_path, monkeypatch):
    """config: the file's kwargs, overridden by the others; rollouts under <run_dir>/rollouts/."""
    monkeypatch.setenv("RLLM_HOME", str(tmp_path / "home"))
    h = harness.AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"config": "config/aidlc-c6.yaml", "uat": "off"}})
    assert h.condition == "c6" and h.uat == "off" and h.uat_level == "L2" and h.finish_tool == "neutral"
    assert h.run_dir == str(tmp_path / "home" / "eval_results" / "aidlc" / "default" / "c6")
    h = harness.AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"config": "config/aidlc-c1.yaml", "run_dir": str(tmp_path / "r" / "c1")}})
    assert h.condition == "c1" and h.run_dir == str(tmp_path / "r" / "c1")


def test_uat_option():
    """uat: on by default, off for training; anything else is rejected."""
    h = harness.AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"condition": "c6"}})
    assert h.uat == "on"
    for value in ("off", "false", "OFF"):
        h = harness.AidlcOpenHandsHarness()
        h.configure({"agent_kwargs": {"condition": "c6", "uat": value}})
        assert h.uat == "off"
    with pytest.raises(ValueError, match="uat must be on or off"):
        harness.AidlcOpenHandsHarness().configure({"agent_kwargs": {"condition": "c6", "uat": "maybe"}})
