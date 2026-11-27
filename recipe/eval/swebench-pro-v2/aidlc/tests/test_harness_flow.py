"""The orchestrator's workflow turn with a stubbed sandbox, simulator and judge.

Exercises ``Orchestrator.workflow_turn`` -> ``Tracker`` -> ``handle_question`` / ``handle_review`` and the
per-turn record files, without a container or a model.
"""

from __future__ import annotations

import json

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
