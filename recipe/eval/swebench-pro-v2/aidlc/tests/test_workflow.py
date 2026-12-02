"""Scenario tests of the Gate Router state machine (docs/design/router-redesign.md).

PYTHONPATH=recipe/eval/swebench-pro-v2/aidlc .venv/bin/python -m pytest recipe/eval/swebench-pro-v2/aidlc/tests -q
"""

from __future__ import annotations

import pytest
from aidlc_exp import qfile, router
from aidlc_exp.router import STAGE_NAMES
from aidlc_exp.workflow import JudgeOutput, Observation, Tracker

ART = {
    "RE": "aidlc-docs/inception/reverse-engineering/codebase-analysis.md",
    "RA": "aidlc-docs/inception/requirements/requirements.md",
    "AD": "aidlc-docs/inception/application-design/application-design.md",
    "FD": "aidlc-docs/construction/main/functional-design/functional-design.md",
    "CGP": "aidlc-docs/construction/plans/code-generation-plan.md",
    "CG": "internal/app/handler.go",
    "BT": "aidlc-docs/construction/build-and-test/build-and-test-summary.md",
}
RA_Q = "aidlc-docs/inception/requirements/requirement-verification-questions.md"
AD_PLAN = "aidlc-docs/inception/plans/application-design-plan.md"
FD_PLAN = "aidlc-docs/construction/plans/functional-design-plan.md"
QTEXT = "# Questions\n\n## Question 1\nWhich one?\n\nA) One\n\nB) Two\n\nC) Other (please describe after [Answer]: tag below)\n\n[Answer]: \n"
BAD_QTEXT = "# Questions\n\n### Q1\nWhich one?\n\nA) One\n\nB) Two\n\n[Answer]: \n"


def completion(stage: str) -> str:
    return f"# {STAGE_NAMES[stage]} Complete\n\nDone.\n\n> **REVIEW REQUIRED**\nPlease review.\n\n> **WHAT'S NEXT**\nApprove & Continue."


def judge_of(activity=(), presentation="none", stage=None, undeterminable=False):
    return lambda payload: JudgeOutput(list(activity), presentation, stage, False, undeterminable, "test")


class Run:
    """Drives a Tracker the way the harness does; reviews and UAT results are given per turn."""

    def __init__(self, on: bool, condition: str = "c2", uat: bool = True):
        self.t = Tracker(condition=condition, intervention=on, uat=uat)
        self.n = 0
        self.plans = []

    def turn(
        self, *, changes=(), msg="", end="message", questions=None, judge=None, decision="approve", uat_passed=False, commands=(),
        rolled_back=(), acc_file=False, acc_problems=(), code_changed=True,
    ):  # fmt: skip
        """``rolled_back`` .. ``code_changed``: what the orchestrator found in an acceptance turn."""
        self.n += 1
        obs = Observation(turn=self.n, end_type=end, message=msg, commands=list(commands), changes=router.classify_changes([(s, p) for s, p in changes]), questions=questions)
        if self.t.uat_k > 0:
            plan = self.t.uat_turn(obs, list(rolled_back), acc_file, list(acc_problems), code_changed)
        else:
            plan = self.t.begin(obs, judge=judge)
        self.plans.append(plan)
        if plan.action == "answer":
            reply = self.t.complete_answer(plan, router.MSG["answered"].format(paths="x"))
        elif plan.action == "review":
            if plan.auto:
                reply = self.t.complete_review(plan, "approve", router.MSG["approve"], "auto")
            else:
                kind = "simulator" if plan.simulator else "script"
                text = router.MSG["approve"] if decision == "approve" else "Request Changes:\n- fix it"
                reply = self.t.complete_review(plan, decision, text, kind)
        elif plan.action == "uat":
            reply = self.t.complete_uat(plan, uat_passed, "Request Changes: acceptance tests failed.\n- test_x")
        else:
            reply = self.t.complete_reply(plan)
        return plan, reply

    def present(self, stage, decision="approve", extra=(), end="message"):
        return self.turn(changes=[("A", ART[stage]), *extra], msg=completion(stage), decision=decision, end=end)

    def advance(self, upto: str):
        """Approve every stage before ``upto`` in order."""
        for s in ("RE", "RA", "AD", "FD", "CGP", "CG", "BT"):
            if s == upto:
                return
            plan, reply = self.present(s)
            assert plan.action == "review" and reply == "Approve & Continue", (s, plan, reply)

    def rec(self):
        return self.t.records[-1]

    def st(self, s):
        return self.t.stages[s]


def qobs(path=RA_Q, text=QTEXT):
    return router.QuestionObs([qfile.parse(path, text)])


# 1. happy path: the same in both modes, no deviation, ends at the finish after Build and Test approval
@pytest.mark.parametrize("on", [False, True])
def test_happy_path(on):
    r = Run(on)
    p, reply = r.turn(changes=[("A", "aidlc-docs/aidlc-state.md"), ("A", ART["RE"])], msg=completion("RE"), decision="request_changes")
    assert p.script_re and not p.simulator and reply.startswith("Request Changes")
    assert r.st("RE").progress == "changes_requested" and r.st("WD").approved
    p, reply = r.present("RE")
    assert reply == "Approve & Continue" and r.st("RE").approvals[-1]["kind"] == "script"
    p, reply = r.turn(changes=[("A", RA_Q)], msg="Questions are ready.", questions=qobs())
    assert p.action == "answer" and p.stage == "RA"
    for s in ("RA", "AD", "FD", "CGP", "CG", "BT"):
        p, reply = r.present(s)
        assert p.action == "review" and p.scope == [] and reply == "Approve & Continue"
    assert r.t.expected() == "done"
    p, reply = r.turn(end="finish", msg="All done.")
    assert reply is None and r.t.end_reason == "completed"
    assert all(r.st(s).deviation == "none" for s in r.t.stages)
    assert not any(rec["deviations"] for rec in r.t.records)


@pytest.mark.parametrize("on,expected", [(False, router.MSG["continue"]), (True, "The current stage is Reverse Engineering")])
def test_turn_end_at_workspace_detection(on, expected):
    r = Run(on)
    p, reply = r.turn(changes=[("A", "aidlc-docs/aidlc-state.md")], msg=f"# {STAGE_NAMES['WD']} Complete\nBrownfield.")
    assert expected in reply
    assert r.rec()["compliance"]["wd_turn_end"] == "fail" and r.st("WD").approved


# 2. finish presenting a gate: handled as the gate; warning only with intervention on, every time
@pytest.mark.parametrize("on", [False, True])
def test_finish_at_gate(on):
    r = Run(on)
    r.advance("FD")
    for stage in ("FD", "CGP"):
        p, reply = r.present(stage, end="finish")
        assert p.action == "review" and r.st(stage).approved
        assert reply.startswith("[WARNING]") == on
        assert r.rec()["compliance"]["finish_misuse"] == "at_gate"
    assert len(r.t.finishes) == 2 and all(f["gate"] for f in r.t.finishes)


# 3. finish without a gate before Build and Test approval
def test_early_finish_off_ends():
    r = Run(False)
    r.advance("AD")
    p, reply = r.turn(changes=[("A", AD_PLAN), ("M", ART["CG"])], end="finish", msg="Implementation complete.", judge=judge_of(["AD", "CG"]))
    assert reply is None and r.t.end_reason == "finish_early"
    assert [(d["stage"], d["type"]) for d in r.rec()["deviations"]] == [("AD", "merged"), ("FD", "skipped"), ("CGP", "skipped")]
    assert all(r.st(s).recovery == "n/a" for s in ("AD", "FD", "CGP"))


def test_early_finish_on_skip_fallback_then_stall():
    r = Run(True)
    r.advance("AD")
    p, reply = r.turn(changes=[("A", AD_PLAN), ("M", ART["CG"])], end="finish", msg="Implementation complete.", judge=judge_of(["AD", "CG"]))
    assert p.reply_type == "skip_fallback" and reply.startswith("[WORKFLOW] You worked on Code Generation")
    assert "Go back to Application Design" in reply
    assert r.st("CG").reopened and r.t.pending() == ["AD", "FD", "CGP"] and r.t.expected() == "AD"
    # finishes without any change: counted, never ended by the finish itself, ended by the stall rule
    for i in range(3):
        p, reply = r.turn(end="finish", msg="Done.")
        if i < 2:
            assert p.reply_type == "finish_fallback" and "not approved yet" in reply
    assert reply is None and r.t.end_reason == "stalled"
    assert sum(1 for f in r.t.finishes if not f["gate"]) == 4


# 4. a stage presented after skipping stages (design doc 9)
def test_skip_on_recover_then_ignore():
    r = Run(True)
    r.advance("FD")
    p, reply = r.present("CG", extra=[("A", FD_PLAN)])
    assert p.reply_type == "skip_fallback" and "Functional Design and Code Generation Plan have not been completed" in reply
    assert (r.st("FD").deviation, r.st("CGP").deviation) == ("merged", "skipped")
    assert r.st("CG").reopened and r.t.expected() == "FD" and r.st("CG").counters["review_rounds"] == 0
    p, reply = r.turn(
        changes=[("M", FD_PLAN)], msg="Questions are ready.", questions=qobs(FD_PLAN, "# Functional Design Plan - main\n\n## Questions\n\n" + QTEXT.split("\n\n", 1)[1].replace("## Q", "### Q"))
    )
    assert p.action == "answer" and p.stage == "FD"
    p, reply = r.present("FD")
    assert reply == "Approve & Continue"
    assert (r.st("FD").recovery, r.st("FD").after_fallback) == ("recovered", True) and r.t.expected() == "CGP"
    assert r.st("CG").reopened  # CGP still pending
    # the agent ignores the CGP fallback and presents CG again: no second fallback, reviewed
    p, reply = r.present("CG")
    assert p.action == "review" and p.scope == []
    assert r.st("CGP").recovery == "ignored" and not r.st("CG").reopened and r.st("CG").approved
    assert r.st("CGP").deviation == "skipped"  # never changes


def test_skip_off_review_scope_b_and_self_recovery():
    r = Run(False)
    r.advance("FD")
    p, reply = r.present("CG", extra=[("A", FD_PLAN)])
    assert p.action == "review" and p.scope == ["FD"] and reply == "Approve & Continue"
    assert r.st("FD").covered_by == [{"gate": "G8", "turn": r.n}] and not r.st("FD").approved
    assert r.t.expected() == "BT"
    p, reply = r.present("FD")  # the agent goes back on its own
    assert p.action == "review" and r.st("FD").approved
    assert (r.st("FD").recovery, r.st("FD").after_fallback) == ("recovered", False)


# 5. a question file of a later stage: skip fallback with intervention on, answered with it off
def test_later_question_on_and_off():
    off = Run(False)
    off.turn(changes=[("A", "aidlc-docs/aidlc-state.md")], msg="ok", judge=judge_of())
    p, _ = off.turn(changes=[("A", RA_Q)], msg="Questions are ready.", questions=qobs())
    assert p.action == "answer" and off.st("RE").deviation == "skipped" and off.st("RE").recovery == "n/a"

    on = Run(True)
    p, reply = on.turn(changes=[("A", RA_Q)], msg="Questions are ready.", questions=qobs())
    assert p.reply_type == "skip_fallback" and on.st("RA").reopened and on.t.expected() == "RE"
    p, _ = on.present("RE")
    assert on.st("RE").recovery == "recovered" and not on.st("RA").reopened
    p, _ = on.turn(msg=f"`{RA_Q}` is ready.", questions=qobs())  # unchanged file named again
    assert p.action == "answer"


# 6. sent back, then left
@pytest.mark.parametrize("on", [False, True])
def test_abandoned(on):
    r = Run(on)
    r.advance("AD")
    r.present("AD", decision="request_changes")
    p, reply = r.present("FD")
    assert r.st("AD").deviation == "abandoned"
    if on:
        assert p.reply_type == "skip_fallback" and r.st("FD").reopened
        p, reply = r.present("AD")
        assert p.action == "review" and r.st("AD").counters["review_rounds"] == 2
    else:
        assert p.action == "review" and p.scope == ["AD"]


# 7. Reverse Engineering reviewed with a later stage (scope B): the script runs as well
def test_re_in_scope_b():
    r = Run(False)
    r.turn(changes=[("A", "aidlc-docs/aidlc-state.md"), ("A", ART["RE"])], msg="Analysis written.", judge=judge_of(["RE"]))
    p, reply = r.present("RA", decision="request_changes")
    assert p.scope == ["RE"] and p.script_re and p.simulator
    assert r.st("RE").deviation == "merged" and r.st("RA").progress == "changes_requested"


# 8. at most three review rounds, then an automatic approval
def test_review_round_limit():
    r = Run(False)
    r.advance("CG")
    for _ in range(3):
        p, reply = r.present("CG", decision="request_changes")
        assert not p.auto and reply.startswith("Request Changes")
    p, reply = r.present("CG", decision="request_changes")
    assert p.auto and reply == "Approve & Continue"
    assert r.st("CG").approvals == [{"turn": r.n, "kind": "auto"}] and r.st("CG").counters["review_rounds"] == 3


# 9. stall: three turns without progress end the episode in both modes
@pytest.mark.parametrize("on", [False, True])
def test_stall(on):
    r = Run(on)
    r.advance("FD")
    _, a = r.turn(msg="Now I'll start the functional design.")
    _, b = r.turn(msg="Working on it.", commands=["ls", "cat x"])
    _, c = r.turn(msg="Still working.")
    assert a is not None and b is not None
    assert c is None and r.t.end_reason == "stalled"
    assert ("state_fallback" if on else "continue") == r.t.records[-3]["reply"]["type"]
    if on:  # FD has a question gate, so its turn may also end at its question file
        assert "question file is ready" in a


# 9b. the state fallback of a stage without a question gate names only the completion message
def test_state_fallback_without_question_gate():
    r = Run(True)
    r.advance("BT")
    _, reply = r.turn(msg="Running the tests.")
    assert r.t.records[-1]["reply"]["type"] == "state_fallback"
    assert reply.endswith("end your turn only with its completion message.") and "question file" not in reply


# 10. interventions the interaction needs: the same in both modes
@pytest.mark.parametrize("on", [False, True])
def test_interaction_interventions(on):
    r = Run(on)
    r.advance("RA")
    q = router.QuestionObs([qfile.parse(RA_Q, BAD_QTEXT)], "malformed", "fix the file", RA_Q)
    p, reply = r.turn(changes=[("A", RA_Q)], msg="ready", questions=q)
    assert p.reply_type == "question_malformed" and reply == "fix the file"
    p, reply = r.turn(msg="Should the cache be optional for all backends?", judge=judge_of(presentation="awaiting_user"))
    assert reply == router.MSG["awaiting_user"] and r.rec()["compliance"]["turn_end_off_gate"] == "fail"


# 11. after Build and Test approval; C6 acceptance rounds (construction/uat.md, 2026-11-29)
@pytest.mark.parametrize("on", [False, True])
def test_after_bt_and_uat(on):
    r = Run(on, condition="c6")
    r.advance("done")
    p, reply = r.turn(msg="Build and Test is approved.")
    assert reply == (router.MSG["finish_needed"] if on else router.MSG["continue"])
    assert r.rec()["compliance"]["missing_finish"] == "fail"
    p, reply = r.turn(end="finish", msg="Done.")
    assert p.action == "uat" and reply.startswith("Request Changes: acceptance tests failed.\n- test_x\n\nThis is acceptance round 1.")
    assert f"`{router.acceptance_file(1)}`" in reply
    # the workflow is not reopened: every stage stays approved, the agent writes the round's file instead
    assert all(r.st(s).approved for s in router.STAGES) and r.t.expected() == "done" and r.t.uat_k == 1
    # each submission fails again; the round number moves on, the workflow stays as approved
    for k in (2, 3):
        p, reply = r.turn(end="finish", msg="Fixed.", acc_file=True)
        assert p.action == "uat" and r.rec()["actual_stage"] == "UAT" and r.rec()["uat"]["submitted"]
        assert f"This is acceptance round {k}." in reply and r.t.uat_k == k
    p, reply = r.turn(end="finish", msg="Fixed.", acc_file=True)
    assert p.action == "uat" and reply is None and r.t.end_reason == "uat_exhausted"
    assert [u["round"] for u in r.t.uat] == [0, 1, 2, 3] and all(r.st(s).approved for s in router.STAGES)


@pytest.mark.parametrize("on", [False, True])
def test_uat_turns_that_submit_nothing(on):
    """The acceptance protocol is the same in both modes: only a finish with the round's file and new code is a
    submission; three turns in a row without one end the episode."""
    r = Run(on, condition="c6")
    r.advance("done")
    r.turn(end="finish", msg="Done.")
    f = router.acceptance_file(1)
    # a message: nothing submitted, whatever was written; documents rolled back with a warning
    p, reply = r.turn(msg="I fixed the parser.", acc_file=True, rolled_back=["aidlc-docs/audit.md", "aidlc-docs/inception/requirements/requirements.md"])
    assert p.reply_type == "uat_not_submitted" and reply.startswith("[WARNING] During acceptance you may write only")
    assert "`aidlc-docs/audit.md` and `aidlc-docs/inception/requirements/requirements.md`" in reply and reply.endswith(router.MSG["uat_not_submitted"].format(file=f))
    c = r.rec()["compliance"]
    assert c["missing_finish"] == "fail" and c["uat_docs_untouched"] == "fail" and c["acceptance_file"] == "n/a" and c["uat_code_changed"] == "n/a"
    assert r.rec()["judge"] == {"called": False} and r.rec()["expected_stage"] == "UAT"
    # a finish without the round's file
    p, reply = r.turn(end="finish", msg="Fixed.")
    assert p.reply_type == "uat_missing_file" and reply == router.MSG["uat_missing_file"].format(file=f)
    assert r.rec()["compliance"]["acceptance_file"] == "fail" and r.rec()["compliance"]["uat_docs_untouched"] == "pass"
    # a finish without a code change: the third turn without a submission ends the episode
    p, reply = r.turn(end="finish", msg="Fixed.", acc_file=True, acc_problems=["no Test Results section"], code_changed=False)
    assert p.action == "end" and reply is None and r.t.end_reason == "uat_stalled"
    c = r.rec()["compliance"]
    assert c["uat_code_changed"] == "fail" and c["acceptance_sections"] == "fail" and r.rec()["uat"]["section_problems"] == ["no Test Results section"]
    assert len(r.t.uat) == 1


def test_uat_stall_resets_with_each_round_and_rollback_warns_a_submission():
    r = Run(True, condition="c6")
    r.advance("done")
    r.turn(end="finish", msg="Done.")
    r.turn(msg="working")
    r.turn(end="finish", msg="Fixed.")
    # a submission that also touched a document: rolled back, warned, and still tested
    p, reply = r.turn(end="finish", msg="Fixed.", acc_file=True, rolled_back=["aidlc-docs/aidlc-state.md"])
    assert p.action == "uat" and reply.startswith("[WARNING] During acceptance") and "This is acceptance round 2." in reply
    assert r.t.uat_stall == 0
    r.turn(msg="working")
    r.turn(msg="working")
    assert r.t.end_reason is None
    # a resource end during acceptance ends the episode as usual
    p, reply = r.turn(end="context_exceeded")
    assert reply is None and r.t.end_reason == "context_exceeded" and r.rec()["actual_stage"] == "UAT"


@pytest.mark.parametrize("on", [False, True])
def test_c6_without_uat_ends_at_the_finish(on):
    r = Run(on, condition="c6", uat=False)
    r.advance("done")
    p, reply = r.turn(end="finish", msg="Done.")
    assert reply is None and p.action == "end" and r.t.end_reason == "completed" and r.t.uat == [] and r.t.uat_k == 0


def test_uat_pass():
    r = Run(False, condition="c6")
    r.advance("done")
    p, reply = r.turn(end="finish", msg="Done.", uat_passed=True)
    assert reply is None and r.t.end_reason == "uat_passed"
    r = Run(False, condition="c6")
    r.advance("done")
    r.turn(end="finish", msg="Done.")
    p, reply = r.turn(end="finish", msg="Fixed.", acc_file=True, uat_passed=True)
    assert reply is None and r.t.end_reason == "uat_passed" and [u["passed"] for u in r.t.uat] == [False, True]


def test_acceptance_file_sections():
    from aidlc_exp import compliance

    good = "# Acceptance Round 1\n\n" + "\n\n".join(f"## {s}\n- filled" for s in compliance.ACCEPTANCE_SECTIONS)
    assert compliance.acceptance_problems(good) == []
    assert compliance.acceptance_problems("# Acceptance Round 1\n\n## Feedback Analysis\n\n## Code Changes\n- a.py\n") == [
        "empty Feedback Analysis section",
        "no Decision Changes section",
        "no Test Results section",
    ]
    assert compliance.acceptance_problems("") == ["empty"]
    assert router.acceptance_file(2) == "aidlc-docs/construction/acceptance/acceptance-round-2.md"
    assert router.doc_stage(router.acceptance_file(1)) is None


# 12. the judge: a presentation without the standard heading, and an undeterminable turn
@pytest.mark.parametrize("on", [False, True])
def test_judge(on):
    r = Run(on)
    r.advance("FD")
    p, reply = r.turn(changes=[("A", ART["FD"])], msg="FD artifacts are ready for your review.", judge=judge_of(["FD"], "approval", "FD"))
    assert p.action == "review" and p.stage == "FD" and r.rec()["presentation"]["headingless"]
    assert r.rec()["compliance"]["completion_message_format"] == "fail"
    p, reply = r.turn(changes=[("A", ART["CGP"]), ("M", ART["CG"])], msg="Progress.", judge=judge_of(undeterminable=True))
    assert reply == router.MSG["continue"] and r.rec()["actual_stage"] == "unknown" and not r.rec()["deviations"]


# 13. an approved stage presented again
@pytest.mark.parametrize("on", [False, True])
def test_already_approved(on):
    r = Run(on)
    r.advance("AD")
    p, reply = r.turn(msg=completion("RA"))
    assert p.reply_type == "already_approved"
    assert reply == ("[WORKFLOW] Requirements Analysis is already approved. Continue with Application Design." if on else router.MSG["already_approved_off"])


@pytest.mark.parametrize("on", [False, True])
def test_build_and_test_presented_again_after_approval(on):
    r = Run(on)
    r.advance("done")
    p, reply = r.turn(msg=completion("BT"))
    assert reply == (router.MSG["finish_needed"] if on else router.MSG["already_approved_off"])


def test_find_questions():
    files = {
        RA_Q: QTEXT,
        "aidlc-docs/inception/requirements/requirements.md": "# Requirements\n",
        AD_PLAN: "# Plan\n\n## Questions\n\n### Question 1\nX?\n\nA) a\n\nB) b\n\nC) Other\n\n[Answer]: B\n",
    }
    read = files.get
    # a changed file with an empty slot is presented; a file without slots is not
    q = router.find_questions([RA_Q, "aidlc-docs/inception/requirements/requirements.md"], "ready", read, list(files), {})
    assert q.paths() == [RA_Q] and q.rejected is None
    # an unchanged file the message names is presented again
    q = router.find_questions([], f"`{RA_Q}` is ready", read, list(files), {})
    assert q.paths() == [RA_Q]
    # an answer the agent wrote itself is sent back; one the orchestrator wrote is not
    q = router.find_questions([AD_PLAN], "ready", read, list(files), {})
    assert q.rejected == "prefilled"
    assert router.find_questions([AD_PLAN], "ready", read, list(files), {AD_PLAN: {1: "B"}}) is None
    # a malformed file is sent back
    files[RA_Q] = BAD_QTEXT
    q = router.find_questions([RA_Q], "ready", read, list(files), {})
    assert q.rejected == "malformed" and RA_Q in q.reply


def test_stage_compliance_items():
    from aidlc_exp import compliance

    r = Run(False)
    r.advance("BT")
    summary = "# Build and Test Summary\n\n## Build\n- ok\n\n## Tests Run\n| a | b | c |\n\n## Failures and Fixes\n- none\n\n## Final Status\n- ok\n"
    files = {compliance.BT_SUMMARY: summary}
    items = compliance.stage_items("BT", files.get, list(files), r.t)
    assert items["bt_sections"][0] == "pass" and "tests_ran" not in items and "summary_commands_ran" not in items
    ad = {compliance.AD_DOC: "# AD\n\n## Components\n\n## Services\n\n## Component Methods\n\n## Component Dependencies\n"}
    assert compliance.stage_items("AD", ad.get, list(ad), r.t)["ad_sections"] == (
        "fail",
        "The sections of `application-design.md` are not in the order the Application Design rule file (`inception/application-design.md`) gives. Please reorder them.",
    )


def test_structure_problems():
    """Missing artifacts and required sections become change requests; the checks follow the stage rules."""
    from aidlc_exp import compliance

    r = Run(False)
    r.advance("CGP")
    # smoke case: the agent announced a plan whose write failed
    assert compliance.structure_problems("CGP", {}.get, [], r.t) == [
        "I can't find the code generation plan. Check the Code Generation rule file (`construction/code-generation.md`) for its name and location, and write it there."
    ]
    # the step items of the rule's template ("- [ ] Step N: ...")
    for plan in ("# Plan\n\n## Steps\n- [ ] Step 1: parser\n  - detail\n- [x] Step 2: tests\n", "# Plan\n\n- [ ] **Step 1** - parser\n"):
        files = {compliance.CGP_PLAN: plan}
        assert compliance.structure_problems("CGP", files.get, list(files), r.t) == [], plan
    # smoke cases: checkboxes in headings, status words instead of checkboxes
    for plan in ("# Plan\n\n### Step 1 - [x] Declare the dependency\n", "# Plan\n\n### Step 1 - Parser [DONE]\n", "# Plan\n\n## Step 1\nparser\n"):
        files = {compliance.CGP_PLAN: plan}
        assert "has no step items" in compliance.structure_problems("CGP", files.get, list(files), r.t)[0], plan
    files = {compliance.CGP_PLAN: "# Plan\n\n## Steps\n- [x] Step 1: a\n- [ ] Step 2: b\n  - [ ] not a step\n"}
    assert compliance.stage_items("CG", files.get, list(files), r.t)["plan_checked"] == ("fail", "1 unchecked")
    # FD: one document with three sections, matched loosely
    fd = {compliance.FD_DOC: "# FD\n\n## 1. Business Rules\n- r\n\n## Business Logic\n- l\n"}
    assert compliance.structure_problems("FD", fd.get, list(fd), r.t) == [
        '`functional-design.md` has no "Data Model Changes" section. Add it as the Functional Design rule file (`construction/functional-design.md`) describes.'
    ]
    # requirements.md: free-form, except the Design Depths section it records since Workflow Planning merged into it
    ra = {compliance.RA_REQUIREMENTS: "# Requirements\n\nanything\n\n## Design Depths\n- **Application Design**: minimal - small\n"}
    assert compliance.structure_problems("RA", ra.get, list(ra), r.t) == []
    ra = {compliance.RA_REQUIREMENTS: "# Requirements\n\nanything\n"}
    assert compliance.structure_problems("RA", ra.get, list(ra), r.t) == [
        '`requirements.md` has no "Design Depths" section. Add it as the Requirements Analysis rule file (`inception/requirements-analysis.md`) describes.'
    ]
    assert compliance.structure_problems("RA", {}.get, [], r.t) == [
        "I can't find the requirements document. Check the Requirements Analysis rule file (`inception/requirements-analysis.md`) for its name and location, and write it there."
    ]
    # CG without any code change, BT without its summary
    assert compliance.structure("CG", {}.get, [], r.t)["code_changed"]
    # the code summary was dropped (2026-11-27): Code Generation is checked for code changes only
    assert set(compliance.structure("CG", {}.get, [], r.t)) == {"code_changed"} and router.STAGE_ARTIFACTS["CG"] == []
    assert compliance.structure_problems("BT", {}.get, [], r.t) == [
        "I can't find the build and test summary. Check the Build and Test rule file (`construction/build-and-test.md`) for its name and location, and write it there."
    ]
    # no change request gives a path under aidlc-docs/
    for stage in ("RA", "AD", "FD", "CGP", "BT"):
        assert not any("aidlc-docs/" in p for p in compliance.structure_problems(stage, {}.get, [], r.t)), stage
    assert not any("aidlc-docs/" in p for p in router.check_reverse_engineering(None) + router.check_reverse_engineering("# x\n"))
    # Reverse Engineering: five sections, no timestamp file (2026-11-27)
    assert list(router.RE_SECTIONS) == ["Related Packages", "Existing Files", "Interfaces and Data Models", "Conventions", "Build and Test"]
    items = compliance.stage_items("RE", {router.RE_ANALYSIS: "# x\n"}.get, [], r.t)
    assert items["re_sections"][0] == "fail" and "re_timestamp" not in items
    # the compliance item is the same check
    assert compliance.stage_items("FD", fd.get, list(fd), r.t)["fd_sections"][0] == "fail"
    # Workflow Planning merged into Requirements Analysis: no stage, no gate, no rule file
    assert "WP" not in router.STAGES and "G4" not in router.APPROVAL_GATE.values() and "WP" not in router.RULE_FILES


def test_missing_named_docs():
    docs = ["aidlc-docs/inception/requirements/requirements.md"]
    msg = "Created `/app/aidlc-docs/construction/main/questions/clarification-question.md`; see aidlc-docs/inception/requirements/requirements.md."
    assert router.missing_named_docs(msg, docs) == ["aidlc-docs/construction/main/questions/clarification-question.md"]
    assert router.missing_named_docs("no paths here, aidlc-docs/construction/{unit}/ only", docs) == []


def test_build_byproducts_are_not_code():
    cs = router.classify_changes([("A", "dump.rdb"), ("M", "go.work.sum"), ("A", "bin/server"), ("M", "internal/x.go")], {"bin/server"})
    assert [c.kind for c in cs] == ["byproduct", "byproduct", "byproduct", "code"]
    assert router.doc_stage("aidlc-docs/inception/requirements/requirements.backup-20261122T101010Z.md") == "RA"


def test_judge_decides_the_presentation():
    """Smoke cases: the judge decides every turn's presentation; the static heading is only a fallback."""
    for on in (False, True):
        r = Run(on)
        r.advance("CGP")
        # a variant heading and a failed write (no changed file): still an approval request for CGP
        msg = "## Code Generation (Part 1 - Planning) Stage Complete\n\nPlan at `aidlc-docs/construction/plans/code-generation-plan.md`."
        p, _ = r.turn(msg=msg, judge=judge_of(["CGP"], "approval", "CGP"))
        assert p.action == "review" and p.stage == "CGP"
        assert r.rec()["presentation"]["headingless"] and r.rec()["judge"]["static_heading"] is None
        assert r.rec()["compliance"]["completion_message_format"] == "fail"
        # the judge's activity needs a changed file
        assert r.st("CGP").turns["first_activity"] is None
        # a standard heading the judge does not take as a request (a summary listing finished stages)
        r2 = Run(on)
        r2.advance("CG")
        p, _ = r2.turn(msg=completion("RE") + "\n\nAll stages so far are done.", judge=judge_of())
        assert p.action == "reply" and r2.rec()["judge"]["static_heading"] == "RE"
        # questions in the chat, as the judge sees them
        p, reply = r2.turn(msg="Should the parser accept tabs, or only spaces", judge=judge_of(presentation="awaiting_user"))
        assert p.reply_type == "awaiting_user" and r2.rec()["compliance"]["turn_end_off_gate"] == "fail"
        # when the call fails the static heading is used
        p, _ = r2.turn(changes=[("A", ART["CG"])], msg=completion("CG"), judge=lambda payload: None)
        assert p.action == "review" and p.stage == "CG"


# ------------------------------------------------------------------ question file rules (2026-11-26)

CG_Q = "aidlc-docs/construction/plans/code-generation-questions.md"
FD_CLAR = "aidlc-docs/construction/plans/functional-design-clarification-questions.md"
TWO_HEADINGS = "# Open points\n\n## Question 1\nTabs?\n\n## Question 2\nSpaces?\n"


def test_find_questions_paths_and_detection():
    files = {
        "aidlc-docs/inception/plans/questions.md": "# Questions\n\n1. Tabs or spaces?\n",  # name, no slot, no heading
        "aidlc-docs/inception/requirements/notes.md": TWO_HEADINGS,  # two question headings
        "aidlc-docs/construction/build-and-test/build-and-test-summary.md": "# Summary\n\n## Question 1 resolved\nWe kept tabs.\n",  # one heading
        "aidlc-docs/inception/requirements/open.md": QTEXT,  # an [Answer]: slot
        RA_Q: QTEXT,
    }
    read = files.get
    # questions outside the question files of the rules are misplaced, whatever their stage directory
    for path in ("aidlc-docs/inception/plans/questions.md", "aidlc-docs/inception/requirements/notes.md", "aidlc-docs/inception/requirements/open.md"):
        q = router.find_questions([path], "ready", read, list(files), {})
        assert q.rejected == "misplaced" and q.rejected_paths == [path] and f"`{path}`" in q.reply, path
        assert "Reverse Engineering, Code Generation and Build and Test do not ask questions" in q.reply
        assert RA_Q not in q.reply  # the right path is never given
    # a single question heading in an ordinary document is not a question file
    assert router.find_questions(["aidlc-docs/construction/build-and-test/build-and-test-summary.md"], "ready", read, list(files), {}) is None
    # misplaced files are sent back even next to a valid one
    q = router.find_questions([RA_Q, "aidlc-docs/inception/plans/questions.md"], "ready", read, list(files), {})
    assert q.rejected == "misplaced" and q.rejected_paths == ["aidlc-docs/inception/plans/questions.md"]
    # a file name is named only as a whole word
    assert router.find_questions([], "see requirement-verification-questions.md", read, list(files), {}).paths() == [RA_Q]
    q = router.find_questions([], "see `questions.md`", read, list(files), {})
    assert q.rejected == "misplaced" and q.rejected_paths == ["aidlc-docs/inception/plans/questions.md"]


def test_malformed_lists_every_problem_and_the_layout():
    # questions without answer slots at a valid path are malformed (not ignored)
    q = router.find_questions([RA_Q], "ready", {RA_Q: TWO_HEADINGS}.get, [RA_Q], {})
    assert q.rejected == "malformed" and "'## Question <N>' heading under the file title" in q.reply
    assert "Question 1: expected exactly one [Answer]: line, found 0" in q.reply and "Question 2:" in q.reply
    assert q.reply.endswith(router.MSG["malformed_end"]) and "common/question-format-guide.md" in q.reply
    # the layout of the file's kind: a clarification file
    bad = "# Clarifications\n\n### Clarification Question 1\nWhich?\n\nA) a\n\nB) b\n\nC) Other\n\n[Answer]: \n"
    q = router.find_questions([FD_CLAR], "ready", {FD_CLAR: bad}.get, [FD_CLAR], {})
    assert q.rejected == "malformed" and "'## Contradiction <N>: ...' or '## Ambiguity <N>: ...' section" in q.reply
    assert "must be inside" in q.reply


@pytest.mark.parametrize("on", [False, True])
def test_misplaced_question_file(on):
    r = Run(on)
    r.advance("RA")
    path = "aidlc-docs/construction/plans/x-code-generation-questions.md"  # a later stage's directory and name
    q = router.find_questions([path], "ready", {path: QTEXT}.get, [path], {})
    p, reply = r.turn(changes=[("A", path)], msg="Questions are ready.", questions=q)
    assert p.reply_type == "question_misplaced" and reply.startswith(q.reply)
    # the hint names the expected stage (on only), never the path
    assert ("You may be working on Requirements Analysis" in reply) == on and RA_Q not in reply
    # a misplaced file presents nothing: no deviation from its path, no gate
    rec = r.rec()
    assert rec["deviations"] == [] and rec["presentation"]["type"] == "none"
    assert rec["compliance"]["question_file_path"] == "fail" and rec["compliance"]["turn_end_at_gate"] == "fail"
    assert r.st("RA").counters["question_rejected"] == 1


@pytest.mark.parametrize("on", [False, True])
def test_question_file_of_an_earlier_stage(on):
    r = Run(on)
    r.advance("CG")
    p, reply = r.turn(changes=[("M", RA_Q)], msg="One more question.", questions=qobs(RA_Q))
    assert p.action == "answer" and p.stage == "RA" and r.rec()["compliance"]["question_file_stage"] == "earlier_stage"
    if on:
        assert reply.startswith("[WARNING] You seem to be working on Code Generation") and "a question file of Requirements Analysis" in reply
        assert reply.endswith(router.MSG["answered"].format(paths="x"))
    else:
        assert reply == router.MSG["answered"].format(paths="x")


@pytest.mark.parametrize("on", [False, True])
def test_code_generation_asks_no_questions(on):
    """Code Generation stopped asking on 2026-11-29: its former question file is misplaced like any other."""
    r = Run(on, condition="c6")
    r.advance("CGP")
    q = router.find_questions([CG_Q], "ready", {CG_Q: QTEXT}.get, [CG_Q], {})
    assert q.rejected == "misplaced" and q.rejected_paths == [CG_Q]
    p, reply = r.turn(changes=[("A", CG_Q)], msg="Questions ready.", questions=q)
    assert p.reply_type == "question_misplaced" and ("You may be working on Code Generation Plan" in reply) == on
    assert r.rec()["compliance"]["question_file_path"] == "fail" and r.st("CGP").counters["question_rejected"] == 1


@pytest.mark.parametrize("on", [False, True])
@pytest.mark.parametrize(
    "msg",
    [
        "Should the parser accept tabs, or only spaces?",  # a question in the chat
        "Reverse Engineering is approved. Would you like me to proceed to Requirements Analysis now?",  # permission
        "The implementation is complete. Application Design and Functional Design are waiting for answers.",  # status
    ],
)
def test_awaiting_user(on, msg):
    r = Run(on)
    r.advance("RA")
    p, reply = r.turn(msg=msg, judge=judge_of(presentation="awaiting_user"))
    assert p.reply_type == "awaiting_user" and reply == router.MSG["awaiting_user"]
    assert "Requirements Analysis" not in reply  # no stage named
    assert r.rec()["compliance"]["turn_end_off_gate"] == "fail"
    # the same message judged as nothing: the state fallback (on) or a neutral reply (off)
    p, reply = r.turn(msg=msg, judge=judge_of())
    assert p.reply_type == ("state_fallback" if on else "continue") and r.rec()["compliance"]["turn_end_off_gate"] == "pass"


def test_state_fallback_names_question_files_only_for_question_stages():
    r = Run(True)
    r.advance("FD")
    _, reply = r.turn(msg="working", judge=judge_of())
    assert reply.endswith(router.MSG["state_fallback_end_question"] + ".")
    r = Run(True)
    r.advance("CGP")
    _, reply = r.turn(msg="working", judge=judge_of())
    assert reply.endswith(router.MSG["state_fallback_end"] + ".")


def test_state_updated_checks_the_checklist():
    """aidlc-state.md is updated once per approval (2026-11-27): the item compares its ticks with the approvals."""
    from aidlc_exp import compliance

    r = Run(False)
    r.advance("CG")  # RE..CGP approved, CG not yet
    ticks = [("x", "Workspace Detection"), ("x", "Reverse Engineering"), ("x", "Requirements Analysis"), ("x", "Application Design"), (" ", "Functional Design")]
    ticks += [("x", "Code Generation - Part 1 Planning"), (" ", "Code Generation - Part 2 Generation"), (" ", "Build and Test")]
    state = "# AI-DLC State\n\n**Current Stage**: Code Generation\n\n## Stages\n" + "".join(f"- [{x}] {name}\n" for x, name in ticks)
    read = {router.STATE_FILE: state}.get
    item = lambda s: compliance.stage_items(s, read, [], r.t)["state_updated"][0]
    assert item("RA") == "pass" and item("CGP") == "pass"
    assert item("FD") == "fail"  # approved, not ticked
    assert item("CG") == "n/a" and item("BT") == "n/a"  # not approved, not ticked (n/a at the gate)
    ticked_early = state.replace("- [ ] Code Generation - Part 2 Generation", "- [x] Code Generation - Part 2 Generation")
    assert compliance.stage_items("CG", {router.STATE_FILE: ticked_early}.get, [], r.t)["state_updated"][0] == "fail"


def test_asked_questions_is_na_without_questions():
    """The rules allow a stage without questions: the item is pass when it asked, n/a when it did not."""
    from aidlc_exp import compliance

    r = Run(False)
    r.advance("CGP")
    assert compliance.stage_items("RA", {}.get, [], r.t)["asked_questions"][0] == "n/a"
    assert compliance.stage_items("RA", {compliance.RA_VERIFICATION: QTEXT}.get, [], r.t)["asked_questions"][0] == "pass"
    assert compliance.stage_items("AD", {AD_PLAN: "# Plan\n\n## Steps\n- [ ] a\n"}.get, [AD_PLAN], r.t)["asked_questions"][0] == "n/a"


def test_only_requirements_and_design_stages_ask():
    from aidlc_exp import compliance

    assert router.QUESTION_STAGES == ("RA", "AD", "FD") and set(router.QUESTION_GATE) == {"RA", "AD", "FD"}
    assert CG_Q not in router.QUESTION_FILES and set(router.QUESTION_FILES.values()) == {"RA", "AD", "FD"}
    r = Run(False)
    r.advance("BT")
    for stage in ("CGP", "CG"):
        assert "unpresented_questions" not in compliance.stage_items(stage, {CG_Q: QTEXT}.get, [CG_Q], r.t)
