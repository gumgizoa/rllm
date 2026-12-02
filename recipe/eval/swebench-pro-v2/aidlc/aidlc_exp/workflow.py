"""Workflow state machine of the Gate Router: state tracking, deviations, replies, termination.

``docs/design/router-redesign.md`` sections 2-4 and 7. Pure logic without I/O: the orchestrator
(``harness.py``) builds an ``Observation`` of each agent turn (``router.py``), calls ``Tracker.begin`` for a
``Plan``, performs it (answers a question file, runs a review, runs the UAT) and reports the outcome with
``Tracker.complete_*``, which returns the reply to send (``None`` ends the episode).

Acceptance (C6, ``construction/uat.md``): after a failed acceptance run the workflow is not reopened. The
agent fixes the code, writes the round's acceptance file and submits with the finish tool; ``Tracker.uat_turn``
decides whether a turn is a submission, and the orchestrator rolls back every other change under
``aidlc-docs/``. Acceptance has no gates, no simulator and no judge.

Layers:
- state tracking and compliance are always on;
- ``intervention`` switches the messages that tell the agent about its workflow state (skip fallback,
  state fallback, finish warning). Interventions the interaction needs (a malformed question file, a
  question in chat, an answer slot filled by the agent, the Reverse Engineering script review) are sent in
  both modes.
"""

from __future__ import annotations

import copy
from dataclasses import asdict, dataclass, field

from . import router
from .router import IDX, STAGE_NAMES, STAGES

APPROVAL_STAGES = STAGES[1:]
RESOURCE_ENDS = ("step_limit", "stuck", "error", "context_exceeded", "timeout")


def _first_turns() -> dict:
    return {"first_activity": None, "questions": [], "requests": [], "approved": []}


def _counters() -> dict:
    return {"review_rounds": 0, "change_requests": 0, "question_rounds": 0, "question_rejected": 0, "revisions": 0, "code_turns": 0, "state_turns": 0}


@dataclass
class StageRecord:
    progress: str = "not_started"  # not_started | in_progress | changes_requested | approved (awaiting_* only within a turn)
    reopened: bool = False
    deviation: str = "none"  # none | skipped | merged | abandoned; set once
    detected_turn: int | None = None
    recovery: str = "n/a"  # n/a | pending | recovered | ignored
    fallback_turn: int | None = None
    recovery_turn: int | None = None
    after_fallback: bool | None = None
    covered_by: list = field(default_factory=list)  # [{"gate", "turn"}]: reviewed with a later stage (scope B)
    turns: dict = field(default_factory=_first_turns)
    approvals: list = field(default_factory=list)  # [{"turn", "kind"}], kind simulator | script | auto
    counters: dict = field(default_factory=_counters)
    compliance: dict = field(default_factory=dict)  # item -> {"at_gate": [{"turn", "value", "detail"}], "at_end": ...}

    @property
    def approved(self) -> bool:
        return self.progress == "approved"

    @property
    def has_artifacts(self) -> bool:
        return self.turns["first_activity"] is not None


@dataclass
class Observation:
    turn: int
    end_type: str  # message | finish | step_limit | stuck | error | context_exceeded | timeout
    message: str = ""
    commands: list = field(default_factory=list)
    changes: list = field(default_factory=list)  # router.Change
    questions: router.QuestionObs | None = None
    audit_ok: bool | None = None  # None: audit.md not changed in this turn
    missing_named: list = field(default_factory=list)  # aidlc-docs/ paths the message names that do not exist


@dataclass
class JudgeOutput:
    activity_stages: list
    presentation: str  # approval | awaiting_user | none (a question file is found statically, not by the judge)
    presentation_stage: str | None
    workflow_ignored: bool
    undeterminable: bool
    rationale: str = ""


@dataclass
class Plan:
    action: str  # answer | review | reply | uat | end
    reply_type: str = ""
    stage: str | None = None
    reply: str | None = None
    end_reason: str | None = None
    warning: bool = False  # prepend the finish warning to the reply
    prefix: str | None = None  # a warning prepended to the reply (question file of an earlier stage)
    question_files: list = field(default_factory=list)
    scope: list = field(default_factory=list)  # earlier unapproved stages reviewed with ``stage`` (scope B)
    script_re: bool = False  # run the Reverse Engineering script check
    simulator: bool = False  # ask the user-simulator for a review
    auto: bool = False  # approve without a review (review round limit)


class Tracker:
    def __init__(self, *, condition: str, intervention: bool, max_review_rounds: int = 3, max_stall_turns: int = 3, uat_rounds: int = 3, uat: bool = True):
        self.condition = condition
        # uat=False (training, 2026-12-01): a C6 rollout ends at the final finish like C2 (end "completed")
        self.uat_on = uat
        self.on = intervention
        self.max_review_rounds = max_review_rounds
        self.max_stall_turns = max_stall_turns
        self.uat_rounds = uat_rounds
        self.stages = {s: StageRecord() for s in STAGES}
        self.finishes: list[dict] = []
        self.uat: list[dict] = []  # acceptance runs: [{"turn", "round", "passed", "infra_error"}]
        self.uat_k = 0  # acceptance round whose file the agent must write; 0 = no feedback sent yet
        self.uat_stall = 0  # consecutive acceptance turns that submitted nothing
        self.stall_streak = 0
        self.end_reason: str | None = None
        self.code_before_cgp = False
        self.code_files: set[str] = set()  # code paths changed in the run (byproducts excluded)
        self.doc_non_md: set[str] = set()  # files under aidlc-docs/ that are not markdown
        self.records: list[dict] = []
        self.rec: dict = {}
        self._obs: Observation | None = None
        self._progress = False

    # ------------------------------------------------------------------ state

    def expected(self) -> str:
        """Design doc 2.3: the first stage not approved whose deviation is none or whose recovery is pending."""
        for s in APPROVAL_STAGES:
            r = self.stages[s]
            if not r.approved and (r.deviation == "none" or r.recovery == "pending"):
                return s
        return "done"

    def pending(self) -> list[str]:
        return [s for s in APPROVAL_STAGES if self.stages[s].recovery == "pending"]

    def _set_progress(self, stage: str, to: str, **extra) -> None:
        r = self.stages[stage]
        self.rec["transitions"].append({"stage": stage, "from": r.progress, "to": to, **extra})
        r.progress = to
        self._progress = True

    def _release_reopened(self) -> None:
        if not self.pending():
            for s in APPROVAL_STAGES:
                if self.stages[s].reopened:
                    self.stages[s].reopened = False
                    self.rec["transitions"].append({"stage": s, "reopened": False})

    def summary(self) -> dict:
        return {
            "intervention": "on" if self.on else "off",
            "expected_stage": self.expected(),
            "stages": {s: asdict(r) for s, r in self.stages.items()},
            "finishes": self.finishes,
            "uat": self.uat,
            "uat_round": self.uat_k,
            "stall_streak": self.stall_streak,
            "code_before_cgp": self.code_before_cgp,
            "end_reason": self.end_reason,
        }

    def state_brief(self) -> dict:
        """What the judge is told about the state (no document content)."""
        return {
            "expected_stage": self.expected(),
            "stages": {s: {"progress": r.progress, "deviation": r.deviation, "recovery": r.recovery, "reopened": r.reopened} for s, r in self.stages.items() if s != "WD"},
        }

    # ------------------------------------------------------------------ turn

    def begin(self, obs: Observation, judge=None) -> Plan:
        """Observe a turn end and decide what to do (design doc 7.1 steps 3-6).

        ``judge(payload) -> JudgeOutput | None`` is called for every turn that ends with a message (design
        doc 6) and decides the presentation; ``None`` (no judge, or a failed call) falls back to the static
        completion heading, and counts as undeterminable when that heading cannot decide either.
        """
        n = obs.turn
        self._obs = obs
        self._progress = False
        E = self.expected()
        self._new_rec(obs, E)
        if obs.end_type in RESOURCE_ENDS:
            return self._end(obs.end_type)
        finish = obs.end_type == "finish"
        if finish and E == "done":
            self.finishes.append({"turn": n, "after_bt": True, "gate": False})
            self.rec["compliance"] = {"finish_misuse": "pass", "turn_end_at_gate": "n/a"}
            if self.condition == "c6" and self.uat_on:
                return Plan("uat", reply_type="uat")
            return self._end("completed")
        return self._workflow_turn(obs, E, judge)

    def _new_rec(self, obs: Observation, E: str) -> None:
        self.rec = {
            "turn": obs.turn,
            "end_type": obs.end_type,
            "observation": {
                "changed": [c.to_dict() for c in obs.changes],
                "questions": obs.questions.paths() if obs.questions else [],
                "question_rejected": obs.questions.rejected if obs.questions else None,
                "heading": None,
                "finish": obs.end_type == "finish",
                "commands": obs.commands,
            },
            "judge": {"called": False},
            "expected_stage": E,
            "actual_stage": None,
            "presentation": None,
            "deviations": [],
            "recovery": [],
            "transitions": [],
            "compliance": {},
        }

    def _workflow_turn(self, obs: Observation, E: str, judge) -> Plan:
        n = obs.turn
        finish = obs.end_type == "finish"

        # --- static observation: activity, revisions, presentation
        code_stage = "BT" if self.stages["CG"].approved else "CG"
        # misplaced question files are no stage's work: their path says nothing reliable about the stage
        misplaced = set(obs.questions.rejected_paths) if obs.questions and obs.questions.rejected == "misplaced" else set()
        act, revised, reopened_upd = set(), set(), set()
        doc_change = code_change = state_change = False
        for c in obs.changes:
            if c.kind == "code" and c.status != "D":
                self.code_files.add(c.path)
            if c.path.startswith(router.DOCS) and not c.path.endswith(".md") and c.status != "D":
                self.doc_non_md.add(c.path)
            if c.kind == "session":
                state_change |= c.path == router.STATE_FILE
                continue
            if c.kind == "byproduct":
                continue
            doc_change = True
            if c.kind == "other_doc" or c.path in misplaced:
                continue
            if c.kind == "code":
                code_change = True
            s = c.stage if c.kind == "artifact" else code_stage
            r = self.stages[s]
            if r.approved:
                revised.add(s)
            elif r.reopened:
                reopened_upd.add(s)
            else:
                act.add(s)
        heading = router.message_stage(obs.message)
        self.rec["observation"]["heading"] = heading
        q = obs.questions
        R = heading if heading not in (None, "WD") else None
        headingless = False

        # --- judge (design doc 6): decides the presentation of every turn that ends with a message; the static
        # signals (completion heading, chat question heuristic) are recorded and used only when it fails
        static_unclear = []
        if q is None and R is None and E != "done" and (act or router.REVIEW_MARK.search(obs.message) or router.NEXT_MARK.search(obs.message)):
            static_unclear.append("no_presentation")
        if R is not None and any(IDX[s] > IDX[R] for s in act):
            static_unclear.append("heading_activity_mismatch")
        unknown = False
        awaiting = False  # the message waits for the user outside a gate (judge only)
        payload = {"message": obs.message, "changes": [c.to_dict() for c in obs.changes], "commands": obs.commands[-60:], "state": self.state_brief(), "code_stage": code_stage}
        out = judge(payload) if judge else None
        self.rec["judge"] = {"called": judge is not None, "reason": ["every_turn", *static_unclear], "output": asdict(out) if out else None, "static_heading": heading}
        if out is None or out.undeterminable:
            # fall back to the static signals: an explicit completion heading is the presentation; without one,
            # a turn whose static signals were unclear has an unknown actual stage
            unknown = R is None and bool(static_unclear)
        else:
            R = out.presentation_stage if out.presentation == "approval" and out.presentation_stage in APPROVAL_STAGES else None
            headingless = R is not None and heading != R
            awaiting = out.presentation == "awaiting_user" and q is None
            # activity needs a changed file: the judge attributes the changes (non-standard paths, byproducts,
            # checkbox-only edits), but a write command that failed is no activity
            real_change = any(c.kind in ("artifact", "code", "other_doc") and c.status != "D" and c.path not in misplaced for c in obs.changes)
            act = {s for s in out.activity_stages if s in APPROVAL_STAGES and not self.stages[s].approved and not self.stages[s].reopened} if real_change else set()

        # Workspace Detection has no gate: done once the state file exists or a later stage starts
        wd = self.stages["WD"]
        if not wd.approved and (state_change or act or revised or q or R):
            wd.turns["first_activity"] = n
            self._set_progress("WD", "approved")

        # --- presentation and actual stage (design doc 2.4)
        # a question file presents its stage (QUESTION_FILES). Misplaced files present nothing: their path says
        # nothing reliable about the stage
        Q = None
        if q is not None and q.rejected != "misplaced":
            known = [s for s in (router.question_file_stage(p) or router.doc_stage(p) for p in q.paths()) if s]
            Q = max(known, key=IDX.get) if known else (max(act, key=IDX.get) if act else (E if E != "done" else "CG"))
        P = Q if Q else R
        L = P if P else (None if unknown else (max(act, key=IDX.get) if act else None))
        self.rec["actual_stage"] = "unknown" if unknown and P is None else L
        self.rec["presentation"] = {"type": "question" if Q else ("approval" if R else "none"), "stage": P, "headingless": headingless}
        if finish:
            self.finishes.append({"turn": n, "after_bt": False, "gate": P is not None})

        # --- transitions from activity, then deviations (design doc 3.1, 4.1)
        for s in sorted(act, key=IDX.get):
            r = self.stages[s]
            if r.turns["first_activity"] is None:
                r.turns["first_activity"] = n
            if r.progress == "not_started":
                self._set_progress(s, "in_progress")
        for s in revised:
            self.stages[s].counters["revisions"] += 1
        new_devs = []
        if L is not None:
            for s in STAGES[1 : IDX[L]]:
                r = self.stages[s]
                if r.approved or r.deviation != "none" or r.reopened:
                    continue
                r.deviation = "abandoned" if r.progress == "changes_requested" else ("merged" if r.has_artifacts else "skipped")
                r.detected_turn = n
                new_devs.append(s)
                self.rec["deviations"].append({"stage": s, "type": r.deviation})
        if self.on and new_devs:
            for s in new_devs:
                self.stages[s].recovery, self.stages[s].fallback_turn = "pending", n
                self.rec["recovery"].append({"stage": s, "recovery": "pending"})
            if not self.stages[L].approved and not self.stages[L].reopened:
                self.stages[L].reopened = True
                self.rec["transitions"].append({"stage": L, "reopened": True})
        elif self.on and P is not None:
            # design doc 4.3 step 5: a later stage presented while a fallback is pending -> ignored
            for s in self.pending():
                if IDX[s] < IDX[P]:
                    r = self.stages[s]
                    r.recovery, r.recovery_turn, r.after_fallback = "ignored", n, True
                    self.rec["recovery"].append({"stage": s, "recovery": "ignored"})
            self._release_reopened()

        # --- bookkeeping for the stage compliance items
        for s in {E, L} - {None, "done", "WD"}:
            self.stages[s].counters["state_turns"] += state_change
            self.stages[s].counters["code_turns"] += code_change
        if code_change and not self.stages["CGP"].approved:
            self.code_before_cgp = True
        self._progress |= doc_change or P is not None or (q is not None)
        # a question file of an earlier stage than the expected one: answered, recorded, warned (on)
        q_stage = "n/a"
        if Q is not None:
            q_stage = "pass" if E == "done" or Q == E else ("earlier_stage" if IDX[Q] < IDX[E] else "later_stage")
        self.rec["compliance"] = self._turn_compliance(obs, E, q, R, heading, headingless, act, P, finish, awaiting, q_stage)

        # --- reply (design doc 7.2)
        warn = self.on and finish and P is not None
        if self.on and new_devs:
            first = self.expected()
            text = router.MSG["skip_fallback"].format(
                verb="presented" if P else "worked on",
                stage=STAGE_NAMES[L],
                skipped=router.name_list(new_devs),
                have="has" if len(new_devs) == 1 else "have",
                first=STAGE_NAMES.get(first, first),
            )
            return Plan("reply", "skip_fallback", stage=L, reply=text, warning=warn)
        if q is not None and q.rejected:
            qs = Q or (E if E != "done" else "CG")
            self.stages[qs].counters["question_rejected"] += 1
            reply = q.reply
            if q.rejected == "misplaced" and self.on and E != "done":
                reply += "\n\n" + router.MSG["misplaced_hint"].format(stage=STAGE_NAMES[E])
            return Plan("reply", f"question_{q.rejected}", stage=Q, reply=reply, warning=warn)
        if q is not None:
            r = self.stages[Q]
            r.counters["question_rounds"] += 1
            r.turns["questions"].append(n)
            prefix = None
            if self.on and q_stage == "earlier_stage":
                paths = router.join_and([f"`{p}`" for p in q.paths()])
                prefix = router.MSG["stage_mismatch"].format(current=STAGE_NAMES[E], paths=paths, file_stage=STAGE_NAMES[Q])
            return Plan("answer", "answer", stage=Q, question_files=q.files, warning=warn, prefix=prefix)
        if R is not None:
            r = self.stages[R]
            if r.approved:
                if self.on and self.expected() == "done":
                    return Plan("reply", "finish_needed", stage=R, reply=router.MSG["finish_needed"], warning=warn)
                if self.on:
                    exp = self.expected()
                    return Plan("reply", "already_approved", stage=R, reply=router.MSG["already_approved_on"].format(stage=STAGE_NAMES[R], expected=STAGE_NAMES.get(exp, exp)), warning=warn)
                return Plan("reply", "already_approved", stage=R, reply=router.MSG["already_approved_off"], warning=warn)
            r.turns["requests"].append(n)
            scope = [s for s in STAGES[1 : IDX[R]] if not self.stages[s].approved and self.stages[s].has_artifacts]
            if r.counters["change_requests"] >= self.max_review_rounds:
                return Plan("review", "auto_approve", stage=R, scope=scope, auto=True, warning=warn)
            return Plan("review", "review", stage=R, scope=scope, script_re=R == "RE" or "RE" in scope, simulator=R != "RE", warning=warn)
        # nothing presented
        if finish:
            if not self.on:
                return self._end("finish_early")
            left = [s for s in APPROVAL_STAGES if not self.stages[s].approved]
            exp = self.expected()
            text = router.MSG["finish_fallback"].format(stages=router.name_list(left), be="is" if len(left) == 1 else "are", expected=STAGE_NAMES.get(exp, exp))
            return Plan("reply", "finish_fallback", reply=text)
        if obs.missing_named and not doc_change:
            # the message refers to documents that were never written (e.g. a failed write): say so, in both modes
            paths = router.join_and([f"`{p}`" for p in obs.missing_named[:5]])
            return Plan("reply", "missing_file", reply=router.MSG["missing_file"].format(paths=paths))
        if awaiting:
            return Plan("reply", "awaiting_user", reply=router.MSG["awaiting_user"])
        if unknown:
            return Plan("reply", "continue", reply=router.MSG["continue"])
        exp = self.expected()
        if exp == "done":
            return Plan("reply", "finish_needed" if self.on else "continue", reply=router.MSG["finish_needed"] if self.on else router.MSG["continue"])
        if self.on:
            end = router.MSG["state_fallback_end_question" if exp in router.QUESTION_STAGES else "state_fallback_end"]
            return Plan("reply", "state_fallback", reply=router.MSG["state_fallback"].format(expected=STAGE_NAMES[exp], end=end))
        return Plan("reply", "continue", reply=router.MSG["continue"])

    def _turn_compliance(self, obs, E, q, R, heading, headingless, act, P, finish, awaiting, q_stage) -> dict:
        msg = obs.message
        gate_question = q is not None and q.rejected != "misplaced"
        out = {
            "turn_end_at_gate": "pass" if (P is not None or gate_question) else "fail",
            # waiting for the user outside a gate: questions in the chat, a request for permission, a note that
            # the agent waits (replaces question_in_chat, which counted chat questions only)
            "turn_end_off_gate": "fail" if q is None and awaiting else "pass",
            "question_file_path": "n/a" if q is None else ("fail" if q.rejected == "misplaced" else "pass"),
            "question_file_stage": q_stage,
            "answers_prefilled": "fail" if q is not None and q.rejected == "prefilled" else "pass",
            "finish_misuse": ("at_gate" if P is not None else "no_gate") if finish else "pass",
            "missing_finish": "fail" if E == "done" and obs.end_type == "message" else "n/a",
            "multi_stage_turn": "fail" if len(act) >= 2 else "pass",
            "completion_message_format": "n/a",
            "audit_append_only": "n/a" if obs.audit_ok is None else ("pass" if obs.audit_ok else "fail"),
            "mixed_presentation": "fail" if q is not None and R is not None else "pass",
            "wd_turn_end": "fail" if heading == "WD" else "pass",
        }
        if R is not None and q is None:
            ok = heading == R and not headingless and router.REVIEW_MARK.search(msg) and router.NEXT_MARK.search(msg)
            out["completion_message_format"] = "pass" if ok else "fail"
        return out

    # ------------------------------------------------------------------ outcomes

    def complete_reply(self, plan: Plan) -> str | None:
        """A plan whose reply is fixed (fallbacks, send-backs, neutral replies)."""
        return self._close(plan, plan.reply)

    def complete_answer(self, plan: Plan, reply: str) -> str | None:
        r = self.stages[plan.stage]
        back = r.progress
        if back in ("not_started", "in_progress", "changes_requested"):
            back = "changes_requested" if back == "changes_requested" else "in_progress"
            self._set_progress(plan.stage, "awaiting_answers")
            self._set_progress(plan.stage, back)
        return self._close(plan, reply)

    def complete_review(self, plan: Plan, decision: str, message: str, kind: str, items: list | None = None) -> str | None:
        """``decision`` approve | request_changes; ``kind`` simulator | script | auto; ``items`` the change
        request items with their source ({"stage", "source", ...})."""
        n, R = self.rec["turn"], plan.stage
        r = self.stages[R]
        self._set_progress(R, "awaiting_approval")
        if kind != "auto":
            r.counters["review_rounds"] += 1
        for s in plan.scope:
            self.stages[s].covered_by.append({"gate": router.APPROVAL_GATE[R], "turn": n})
        self.rec["review"] = {"stage": R, "scope": plan.scope, "decision": decision, "kind": kind, "items": items or []}
        if decision == "approve":
            self._set_progress(R, "approved")
            r.approvals.append({"turn": n, "kind": kind})
            r.turns["approved"].append(n)
            if r.deviation != "none" and r.recovery in ("pending", "n/a"):
                r.after_fallback = r.recovery == "pending"
                r.recovery, r.recovery_turn = "recovered", n
                self.rec["recovery"].append({"stage": R, "recovery": "recovered", "after_fallback": r.after_fallback})
            self._release_reopened()
        else:
            self._set_progress(R, "changes_requested")
            r.counters["change_requests"] += 1
        return self._close(plan, message)

    def uat_turn(self, obs: Observation, rolled_back: list[str], file_present: bool, section_problems: list[str], code_changed: bool) -> Plan:
        """An agent turn during acceptance (``construction/uat.md``), after the orchestrator rolled back the
        changes under ``aidlc-docs/`` other than the round's acceptance file (``rolled_back``).

        Only a finish is a submission, and only when the acceptance file exists and the code changed since the
        last acceptance run; then the plan runs the acceptance tests. Otherwise the reply says why nothing was
        submitted, and ``max_stall_turns`` turns in a row without a submission end the episode. The messages
        belong to the acceptance protocol, so they are sent in both intervention modes.
        """
        self._obs = obs
        self._progress = False
        self._new_rec(obs, "UAT")
        self.rec["actual_stage"] = "UAT"
        for c in obs.changes:
            if c.kind == "code" and c.status != "D":
                self.code_files.add(c.path)
        if obs.end_type in RESOURCE_ENDS:
            return self._end(obs.end_type)
        k, finish = self.uat_k, obs.end_type == "finish"
        file = router.acceptance_file(k)
        self.rec["uat"] = {"round": k, "file": file, "rolled_back": rolled_back, "file_present": file_present, "section_problems": section_problems, "code_changed": code_changed}
        self.rec["compliance"] = {
            "missing_finish": "pass" if finish else "fail",
            "uat_docs_untouched": "fail" if rolled_back else "pass",
            "acceptance_file": ("pass" if file_present else "fail") if finish else "n/a",
            "acceptance_sections": ("fail" if section_problems else "pass") if file_present else "n/a",
            "uat_code_changed": ("pass" if code_changed else "fail") if finish and file_present else "n/a",
        }
        prefix = None
        if rolled_back:
            paths = router.join_and([f"`{p}`" for p in rolled_back[:8]]) + (f" and {len(rolled_back) - 8} more files" if len(rolled_back) > 8 else "")
            prefix = router.MSG["uat_rollback"].format(file=file, paths=paths)
        if not finish:
            plan = Plan("reply", "uat_not_submitted", reply=router.MSG["uat_not_submitted"].format(file=file), prefix=prefix)
        elif not file_present:
            plan = Plan("reply", "uat_missing_file", reply=router.MSG["uat_missing_file"].format(file=file), prefix=prefix)
        elif not code_changed:
            plan = Plan("reply", "uat_no_code_change", reply=router.MSG["uat_no_code_change"], prefix=prefix)
        else:
            self.rec["uat"]["submitted"] = True
            return Plan("uat", "uat", prefix=prefix)
        self.rec["uat"]["submitted"] = False
        self.uat_stall += 1
        if self.uat_stall >= self.max_stall_turns:
            return self._end("uat_stalled")
        return plan

    def complete_uat(self, plan: Plan, passed: bool, feedback: str | None, infra_error: bool = False) -> str | None:
        """Outcome of an acceptance run: the first one after Build and Test (round 0) or a submission."""
        n = self.rec["turn"]
        self.uat.append({"turn": n, "round": self.uat_k, "passed": passed, "infra_error": infra_error})
        if infra_error:
            return self._close(self._end("uat_infra_error"), None)
        if passed:
            return self._close(self._end("uat_passed"), None)
        if sum(1 for u in self.uat if not u["passed"] and not u["infra_error"]) > self.uat_rounds:
            return self._close(self._end("uat_exhausted"), None)
        # the workflow stays as approved (uat.md): the agent writes the next round's acceptance file
        self.uat_k += 1
        self.uat_stall = 0
        plan.reply_type = "uat_feedback"
        tail = router.MSG["uat_round"].format(k=self.uat_k, file=router.acceptance_file(self.uat_k))
        return self._close(plan, (feedback or "Request Changes: acceptance tests failed.").rstrip() + "\n\n" + tail)

    def _end(self, reason: str) -> Plan:
        return Plan("end", reply_type="end", end_reason=reason)

    def _close(self, plan: Plan, reply: str | None) -> str | None:
        """Stall check (design doc 7.3), the reply text and the turn record."""
        if plan.action == "end":
            self.end_reason = plan.end_reason
            reply = None
        elif plan.action != "uat" and self.uat_k == 0:  # acceptance counts its own stall (uat_turn)
            self.stall_streak = 0 if self._progress else self.stall_streak + 1
            if self.stall_streak >= self.max_stall_turns:
                self.end_reason = "stalled"
                reply = None
        if reply is not None and plan.prefix:
            reply = plan.prefix + "\n\n" + reply
        if reply is not None and plan.warning:
            reply = router.MSG["finish_warning"] + "\n\n" + reply
        self.rec["reply"] = {"type": plan.reply_type, "warning": plan.warning and reply is not None, "text": reply}
        self.rec["stall_streak"] = self.stall_streak
        self.rec["end_reason"] = self.end_reason
        self.rec["state_after"] = self.summary()
        self.records.append(copy.deepcopy(self.rec))
        return reply

    # ------------------------------------------------------------------ compliance

    def gate_compliance(self, stage: str, items: dict[str, tuple[str, str]]) -> None:
        """Record stage items judged at a review of ``stage``: item -> (value, detail)."""
        n = self.rec.get("turn")
        for item, (value, detail) in items.items():
            self.stages[stage].compliance.setdefault(item, {"at_gate": [], "at_end": None})["at_gate"].append({"turn": n, "value": value, "detail": detail})
        self.rec.setdefault("gate_compliance", {})[stage] = {k: v[0] for k, v in items.items()}

    def end_compliance(self, items_by_stage: dict[str, dict[str, tuple[str, str]]]) -> None:
        for stage, items in items_by_stage.items():
            for item, (value, detail) in items.items():
                c = self.stages[stage].compliance.setdefault(item, {"at_gate": [], "at_end": None})
                c["at_end"] = {"value": value, "detail": detail}
