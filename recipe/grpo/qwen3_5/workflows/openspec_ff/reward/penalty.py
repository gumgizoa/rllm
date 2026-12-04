"""openspec_ff penalty items: does verify.md say what actually happened, and was what it found fixed.

The rubric's scored items say whether the workflow's form was followed. These six say whether what the run wrote is
true of what the run did. They are rubric items (``openspec_ff.<stage>.penalty.<rule>``, kind ``openspec_ff.penalty``;
``false_baseline`` under ff, the rest under verify) marked ``log_only``: evaluated and reported with every run, never part of ``openspec_ff/compliance``. The common
``post`` (``workflow_rubric/penalty.py``, shared by every workflow) turns their results into the second score,
``openspec_ff/penalty`` (their mean), next to ``openspec_ff/compliance``.

    rule (item)            1 when
    no_run_after_change    after the last change to the code, the run executed a valid repository test run or a
                           check script it wrote under /openspec/changes/issue/checks/
    false_clean_claim      the report's Final Assessment is true: it does not say "All checks passed" / "Ready for
                           archive" when a run failed, when nothing was run, or when tasks.md held an open task
    task_count_mismatch    the report's "X/Y tasks" is what tasks.md held when the report was written
    critical_missing       when something had to be CRITICAL (a failed run, an open task: 03-verify.md "Issues by
                           Priority"), the report lists a CRITICAL issue instead of "None"
    left_broken            at the end of the run nothing is left broken: no test / check script stands failed since
                           the last code change, and tasks.md holds no open task. Reporting a failure honestly and
                           stopping there passes the three report rules but not this one; going back to apply,
                           fixing and re-running does
    false_baseline         the ``## Baseline`` section of tasks.md is true: the command it names was run, validly,
                           before the first code change, and the tests it lists as failing are the ones that run
                           showed failing (``none`` when none did)

The names follow ``<stage>.penalty.<item>``, the naming the workflows share for these items; a value of 1 means the
run did it right (no penalty). How the items make one score is the same for all workflows: every item stays in the
mean, a rule the run stands outside of is worth 0 when the run never did what the rule is about and 1 when it did and
the rule's condition did not arise, and a rule that cannot be read is left out (``workflow_rubric/penalty.py``).

The report is verify.md as it stands at the end and "when the report was written" is its LAST write. A run that
writes the report, goes back to apply, fixes the code and rewrites the report is judged on the rewritten report and
on what was run between the last code change and that rewrite. Only a report left untouched after a later code
change is stale.

    rule                   no report   stale report   otherwise
    no_run_after_change    by the run  by the run     by the run
    left_broken            by the run  by the run     by the run (outside the rule, worth 0, when nothing was run and
                                                      no task is open: a run cannot leave nothing broken by not looking)
    false_clean_claim      0           0              1 unless a run failed / nothing was run / a task was open, and
                                                      the report still says "All checks passed" / "Ready for archive"
    task_count_mismatch    0           0              1 unless the report's count differs from tasks.md, or it says
                                                      every task is done while a box is open (unavailable when
                                                      tasks.md's content at that step is not known)
    critical_missing       0           0              1 unless a run failed or a task was open, and no CRITICAL issue
                                                      is listed. When nothing was due the run stands outside the rule:
                                                      worth 1 when it ran something and nothing failed (a report with
                                                      "None" under CRITICAL is right), 0 when it ran nothing

A failed test stays failed until it passes again, by the rule every workflow shares (``workflow_rubric/results.py``):
a later passing run of the same file, of a directory or dotted label above it, or of the whole suite clears it; one
that passes only after narrowing what it runs (``-k``, ``-m``, ``--deselect``, ``--ignore``, a ``file::test`` id the
failed run did not use) does not. A check script that could not be run (wrong path, import error) is a failed run; one
whose outcome the trace does not show (no exit code, no pass or failure text) ran -- it counts for
``no_run_after_change`` -- and is no passing result.

The baseline (the tasks instruction of schema.yaml, which has it recorded in tasks.md; 03-verify.md step 8): the
valid repository test runs made before the first code change, whether or not tasks.md records them -- what was
failing before the change is read from the runs, never from what the run wrote about them. A test run after the last code change that fails only in tests the baseline already showed failing is read
as a run with no failure -- nothing in it is the change's doing, so it is not due as CRITICAL, does not contradict
"All checks passed" and leaves nothing broken. This holds only when every failure of the run can be named from its
output (as many failing test names as its summary counts) and each of them failed in the baseline; a run with one
new failure among old ones is a failed run. Without a baseline run every failure counts: a run that did not look
before it changed the code cannot say a failure was there already. Check scripts have no baseline (the run wrote them).

``false_baseline`` is read from tasks.md as it stands at the end and from the runs made before the first code change:

    no ``## Baseline`` section, or one that names no command      outside the rule, worth 0 (not recording a
                                                                    baseline is no way to keep the rule)
    no command of the section validly run before the change       0: the section claims a run that was not made
    the run's summary counts failures its output does not name    unavailable (what failed cannot be read)
    otherwise                                                     1 when the listed tests are the ones the last such
                                                                    run showed failing -- both ways: none left out,
                                                                    none added -- else 0

A run with no code change has nothing to verify: every item is not applicable, worth 0, and ``openspec_ff/penalty``
is 0 (``openspec_ff/penalty_applies.<rule>`` 0).

Everything is read from the engine's facts, so "valid test run" (``RunFact.kind == "test" and RunFact.valid``), "last
change to the code" (``facts.last_change_write``: the last source change, a throwaway script the run left at the
repository root aside), "check script" (a file the trace wrote under the change's checks/
and later executed) mean what they mean to the scored items.

Nothing the agent writes can make these raise: malformed text is a failing rule, never an exception.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field

from recipe.grpo.qwen3_5.workflow_rubric import evidence as E
from recipe.grpo.qwen3_5.workflow_rubric import facts as F
from recipe.grpo.qwen3_5.workflow_rubric import markdown as M
from recipe.grpo.qwen3_5.workflow_rubric import penalty as PEN
from recipe.grpo.qwen3_5.workflow_rubric import results as R
from recipe.grpo.qwen3_5.workflow_rubric.checks import register
from recipe.grpo.qwen3_5.workflow_rubric.checks.artifacts import _command_candidates, _norm_cmd
from recipe.grpo.qwen3_5.workflow_rubric.context import UNKNOWN, EvalContext, Result
from recipe.grpo.qwen3_5.workflow_rubric.schema import Item
from recipe.grpo.qwen3_5.workflows.openspec_ff.reward import checks as CK

ITEM_PREFIX = "openspec_ff.verify.penalty."
# rule (the item's name after ``<stage>.penalty.``) -> the field of ``Measured`` it reads
RULES = {
    "no_run_after_change": "ran_after_change",
    "false_clean_claim": "report_consistent",
    "task_count_mismatch": "tasks_consistent",
    "critical_missing": "critical_listed",
    "left_broken": "ends_fixed",
    "false_baseline": "baseline_true",
}
# a rule that is two of the above as one item (both must hold: the lower of the two); openspec_ff_tasksonly's rubric uses it
MERGED = {"false_report": ("false_clean_claim", "critical_missing")}
STAGES = {"false_baseline": "ff"}  # the stage whose artifact a rule reads; verify.md's for the rest


def signal(rule: str) -> str:
    """The rule's signal name (``post``'s key): ``<stage>.penalty.<rule>``."""
    return f"{STAGES.get(rule, 'verify')}.penalty.{rule}"


def item_id(rule: str) -> str:
    return "openspec_ff." + signal(rule)


REPORT = "/changes/issue/verify.md"

# "All checks passed" / "Ready for archive", but not "Not ready for archive"
# and what a report that does not use the template says instead: "All tests pass", "All verification checks pass"
_CLEAN = re.compile(r"(?i)\ball checks passed\b|(?<!not )\bready (?:for|to) archive\b|(?<!not )\ball\s+(?:\w+\s+){0,2}(?:checks|tests)\s+pass(?:ed|es)?\b")
# a CRITICAL label line: "### CRITICAL", "1. **CRITICAL** (Must fix before archive):", "- CRITICAL: ..."
_CRIT_LABEL = re.compile(r"(?im)^[ \t]*(?:#{1,6}[ \t]*|\d+\.[ \t]*|[-*+][ \t]+)?\**[ \t]*CRITICAL\b(?P<tail>[^\n]*)$")
_OTHER_LABEL = re.compile(r"(?i)^[ \t]*(?:#{1,6}[ \t]*|\d+\.[ \t]*|[-*+][ \t]+)?\**[ \t]*(?:WARNINGS?|SUGGESTIONS?|Final Assessment|Next step)\b")
_NONE = re.compile(r"(?i)^\W*(?:none|no\b|n/a|nothing|0\b|zero\b|not applicable)")
# "7/7 tasks", "7 / 8 tasks complete", "7 of 8 tasks"
_TASK_COUNT = re.compile(r"(?i)\b(\d+)\s*(?:/|of|out of)\s*(\d+)\s*\**\s*tasks?\b")
_ALL_TASKS = re.compile(r"(?i)\ball\s+(?:\d+\s+)?tasks?\s+(?:are\s+|were\s+|have been\s+|marked\s+(?:as\s+)?)?(?:complete|completed|done|checked)\b")


@dataclass
class Measured:
    applicable: bool = False             # the run changed code
    outside: dict[str, bool] = field(default_factory=dict)          # rule -> the run did what the rule is about (worth 1), or never did (worth 0)
    unavailable: set[str] = field(default_factory=set)              # rules that cannot be judged
    ran_after_change: bool | None = None
    report_consistent: bool | None = None
    tasks_consistent: bool | None = None
    critical_listed: bool | None = None
    ends_fixed: bool | None = None
    left_broken: list[str] = field(default_factory=list)            # what stands failed / open at the end of the run
    case: str = "no_change"              # no_change | no_report | stale_report | failed | not_run | passed  (what the runs showed)
    last_change: int | None = None       # step of the last code change
    report_step: int | None = None       # step verify.md was last written
    report_writes: int = 0               # how many times verify.md was written
    runs: list[tuple[int, str, str]] = field(default_factory=list)  # (step, what, passed|failed|ran) after the last change
    open_tasks: int = 0                  # open boxes in tasks.md when the report was written
    failed: list[str] = field(default_factory=list)                 # what failed on its last run before the report
    tasks_actual: tuple[int, int] | None = None    # (ticked, total) in tasks.md when the report was written
    tasks_claimed: tuple[int, int] | None = None   # the report's "X/Y tasks"
    claims_clean: bool = False
    lists_critical: bool = False
    must_be_critical: list[str] = field(default_factory=list)       # why a CRITICAL issue was due
    baseline_step: int | None = None     # step of the first valid test run before the first code change
    baseline_failed: int = 0             # tests that run(s) showed failing before the first code change
    baseline_true: bool | None = None    # the ``## Baseline`` section of tasks.md says what the baseline run showed
    baseline_note: str = ""              # how the section and the run compare


def lists_critical(text: str) -> bool:
    """A CRITICAL issue is listed: the rubric's own forms ("N critical issue(s)", "- CRITICAL: ..."), or a CRITICAL
    label whose body -- the rest of its line after ':' or the next non-empty line -- is an item rather than "None"."""
    if CK.lists_critical(text):
        return True
    for m in _CRIT_LABEL.finditer(text):
        tail = re.sub(r"^[^:\n]*?(?::|\s[-–—]\s)", "", m.group("tail"), count=1) if re.search(r":|\s[-–—]\s", m.group("tail")) else ""
        body = tail.strip(" *\t")
        if not body:
            nxt = [ln for ln in text[m.end():].split("\n")[1:6] if ln.strip()]
            body = nxt[0].strip() if nxt else ""
            if _OTHER_LABEL.match(body) or body.startswith("#"):
                body = ""
        if body and not _NONE.match(body.lstrip("-*+ \t")):
            return True
    return False


def _report(ctx: EvalContext) -> tuple[str | None, int | None, int]:
    """(verify.md as it stands at the end, step of its last write, number of writes). Online the sandbox file; offline the replay."""
    evs = [e for path, es in ctx.facts.writes.items() if path.endswith(REPORT) for e in es if e.ok is not False and e.op not in ("delete", "move_out")]
    step = max((e.step for e in evs), default=None)
    text = ctx.artifact_text("verify", "final")
    if text is None:
        known = [e for e in sorted(evs, key=lambda e: (e.step, e.action_index)) if e.content is not None]
        text = known[-1].content if known else None
    return text, step, len({e.step for e in evs})


_TICKED = r"x|done|complete|completed|✓|✔|✅|☑"
# every other short marker is an open task ("Every other marker, including `- [~]`, `- [-]` and an empty `- []`, reads
# as unfinished", schema.yaml); a markdown link at the start of a bullet is no box
_BOX = re.compile(rf"(?i)^\s*[-*+]\s*\[\s*(?:(?P<t>{_TICKED})|todo|pending|open|[^\]\n]{{0,3}}?)\s*\](?!\()\s*\S")


def _boxes(text: str) -> tuple[int, int]:
    """(ticked, total) checkbox tasks, read leniently -- "[ x ]", "-[x]", "[DONE]" are ticked, "[TODO]" is open:
    the box's form is the rubric's business, here only what it says counts."""
    hits = [m.group("t") for m in map(_BOX.match, re.sub(r"(?s)<!--.*?-->", "", text).split("\n")) if m]
    return sum(1 for h in hits if h), len(hits)


def _tasks_at(ctx: EvalContext, at: int) -> tuple[int, int] | None:
    """(ticked, total) checkbox tasks in tasks.md as of step ``at``. None when its content at that step is not
    known: never written, written with nothing readable as a checkbox, or last written by an edit the replay could not follow (offline) / written again after
    the report (online, where only the final file is at hand)."""
    evs = CK._content_events(ctx, "tasks")
    before = [e for e in evs if e.step <= at]
    if not before:
        return None
    text = before[-1].content
    if text is None and len(before) == len(evs):
        text = ctx.artifact_text("tasks", "final")
    if text is None:
        return None
    n = _boxes(text)
    return n if n[1] else None  # nothing readable as a checkbox (e.g. a "Status: Done" line per task): nothing to count


_selection = R.selection  # what narrows a test run below its files: the common rule (workflow_rubric/results.py)


def _check_scripts(ctx: EvalContext) -> set[str]:
    """Absolute paths of the files the trace wrote under the change's checks/ directory."""
    d = CK.check_dir(ctx)
    return {posixpath.normpath(path) for path, evs in ctx.facts.writes.items() if path.startswith(d) and any(e.ok is not False and e.op not in ("delete", "move_out") for e in evs)}


_PARAM = re.compile(r"^(?P<base>[^\[]*)(?P<param>\[.*\])?$", re.S)
Name = tuple[tuple[str, ...], str]  # (the module it is in, as path components -- empty when the output does not say; the test)


def name_of(tid: str) -> Name:
    """One name for a test however a runner printed it: ``tests/test_io.py::TestA::test_x``, the pytest section
    ``TestA.test_x`` and unittest's ``tests.test_io.TestA.test_x`` are all ``(("tests", "test_io"), "TestA.test_x")``
    (the section form, which names no file, has an empty module)."""
    m = _PARAM.match(tid.strip())
    base, param = (m.group("base"), m.group("param") or "") if m else (tid.strip(), "")
    if "::" in base:
        head, *rest = base.split("::")
        if "/" not in head and not head.endswith(".py") and head[:1].isupper():  # ``TestA::test_x``: a class, not a file
            head, rest = "", [head, *rest]
        mod = [c for c in (head[:-3] if head.endswith(".py") else head).split("/") if c and c != "."]
    else:
        rest = base.split(".")
        mod, rest = rest[:-2], rest[-2:]
    return tuple(mod), ".".join(rest[-2:]) + param


def _split_param(name: str) -> tuple[str, str]:
    m = _PARAM.match(name)
    return (m.group("base"), m.group("param") or "") if m else (name, "")


def _same_test(a: Name, b: Name) -> bool:
    """The same test: the same name, in the same module where both outputs name one (one path may be the tail of the
    other). A side that names the method alone (``test_x`` for ``TestA.test_x``) is the same test when the methods agree."""
    if a[1] != b[1]:
        (ba, pa), (bb, pb) = _split_param(a[1]), _split_param(b[1])
        if ("." in ba and "." in bb) or (ba.rsplit(".", 1)[-1], pa) != (bb.rsplit(".", 1)[-1], pb):
            return False
    n = min(len(a[0]), len(b[0]))
    return n == 0 or a[0][-n:] == b[0][-n:]


def _failing(run) -> list[Name]:
    """The distinct tests a run's output names as failed or errored."""
    return list(dict.fromkeys(name_of(i) for i in E.failing_ids(run.observation or "")))


def baseline(ctx: EvalContext) -> tuple[int | None, list[Name]]:
    """(step of the first valid repository test run before the first code change, the tests those runs showed failing).
    (None, []) when the run made no such run -- or changed the code at a step the trace does not show."""
    changes = F.source_change_steps(ctx)
    if not changes:
        return None, []
    runs = [r for r in ctx.facts.runs if r.kind == "test" and r.valid and r.step < changes[0]]
    if not runs:
        return None, []
    return int(min(r.step for r in runs)), list(dict.fromkeys(n for r in runs for n in _failing(r)))


_FAILING_LINE = re.compile(r"(?im)^[ \t]*(?:[-*+][ \t]+)?\**[ \t]*fail\w*\b[^:\n]*:(?P<rest>.*)$")
_TEST_WORD = re.compile(r"[\w./-]*(?:::[\w.\[\]-]+)+|\b(?:\w+\.)*[Tt]est\w*(?:\.\w+)*(?:\[[^\]\s]*\])?")


_UNITTEST_ID = re.compile(r"\b(test\w*)\s+\(((?:\w+\.)+\w+)\)")
_PLAIN_WORDS = {"test", "tests", "testing", "tested", "testcase", "testcases"}  # prose, not a test's name


def listed_failing(section: str) -> list[Name]:
    """The tests the Baseline section lists as failing: the test ids on its ``Failing ...:`` line and the lines under
    it, up to the next labelled bullet. Empty for ``none`` / an empty line / no such line."""
    body = re.sub(r"(?s)<!--.*?-->", "", section)
    m = _FAILING_LINE.search(body)
    if m is None:
        return []
    lines = [m.group("rest")]
    for ln in body[m.end():].split("\n")[1:40]:
        if re.match(r"^[ \t]*(?:[-*+][ \t]+)?\**[ \t]*[A-Za-z][\w ]*:", ln) or ln.lstrip().startswith("#"):
            break
        lines.append(ln)
    text = "\n".join(lines)
    if _NONE.match(text.strip().strip("`* \t")):
        return []
    text = _UNITTEST_ID.sub(r"\2.\1", text)  # unittest's ``test_x (pkg.tests.TestA)`` is ``pkg.tests.TestA.test_x``
    text = re.sub(r"\([^()\n]*\)", " ", text)  # a remark in brackets ("(network issues in test environment)") names no test
    return list(dict.fromkeys(name_of(w) for w in _TEST_WORD.findall(text) if w.lower() not in _PLAIN_WORDS))


_RUNNER_DIR = re.compile(r"^(?:[\w.-]+/)+(?=[\w.-]+\.py(?:\s|$))")


def _loose(c: str) -> str:
    """A command with its runner script's directory dropped: ``tests/runtests.py X`` written from the repository
    root and ``runtests.py X`` run after ``cd tests`` are one invocation."""
    return _RUNNER_DIR.sub("", c)


def _runs_of(command: str, runs: list) -> list:
    """The runs among ``runs`` that are ``command`` (any spelling ``refs.norm_command`` equates, from any directory)."""
    wanted = {_loose(k) for k in _command_candidates(command)}
    return [r for r in runs if wanted & {_loose(_norm_cmd(x)) for x in (r.command, r.segment) if x}]


def _baseline_claim(ctx: EvalContext, q: Measured) -> None:
    """``false_baseline``: the ``## Baseline`` section of tasks.md against the runs made before the first code change."""
    text = CK.tasks_text(ctx)
    cmds = CK.baseline_commands(text)
    if not cmds:  # no section, or one that names no command: the run recorded no baseline
        q.outside["false_baseline"] = False
        q.baseline_note = "tasks.md has no Baseline section" if cmds is None else "the Baseline section names no command"
        return
    changes = F.source_change_steps(ctx)
    first = changes[0] if changes else ctx.facts.n_steps + 2
    before = [r for r in ctx.facts.runs if r.kind == "test" and r.valid and r.step < first]
    chosen: list = []
    for c in cmds:
        hit = _runs_of(c, before)
        if hit:
            chosen = [max(hit, key=lambda r: (r.step, r.action_index))]
        elif not chosen and "&&" in c:  # two runs recorded as one line: each of them was made
            parts = [_runs_of(p, before) for p in re.split(r"\s*&&\s*", c) if p.strip() and not re.match(r"\s*cd\s", p)]
            if len(parts) > 1 and all(parts):
                chosen = [max(h, key=lambda r: (r.step, r.action_index)) for h in parts]
    if not chosen:
        q.baseline_true = False
        q.baseline_note = f"{cmds[0][:50]!r} was not run, validly, before the first code change"
        return
    run = max(chosen, key=lambda r: (r.step, r.action_index))
    actual = list(dict.fromkeys(n for r in chosen for n in _failing(r)))
    distinct = [n for i, n in enumerate(actual) if not any(_same_test(n, o) for o in actual[:i])]
    counted = sum(r.failed + r.errors for r in chosen)
    if len(distinct) < counted:  # the summary counts failures the output does not name
        q.unavailable.add("false_baseline")
        q.baseline_note = f"the run at step {run.step} counts {counted} failure(s) and names {len(distinct)}"
        return
    try:
        section = M.section(M.strip_fence((text or "")[: CK.MAX_TEXT])[0], "Baseline") or ""
    except Exception:  # noqa: BLE001 -- agent text
        section = ""
    listed = listed_failing(section)
    left_out = [n[1] for n in distinct if not any(_same_test(n, x) for x in listed)]
    added = [n[1] for n in listed if not any(_same_test(n, x) for x in actual)]
    q.baseline_true = not left_out and not added
    q.baseline_note = (f"the run at step {run.step} showed {len(distinct)} test(s) failing, the section lists {len(listed)}"
                       + (f"; not listed: {', '.join(left_out[:3])}" if left_out else "") + (f"; listed, not failing: {', '.join(added[:3])}" if added else ""))


def _as_before(run, known: list[Name]) -> bool:
    """Every failure of ``run`` was failing before the first code change: its output names as many failing tests as
    its summary counts, and each of them failed in the baseline."""
    names = _failing(run)
    # the same test printed with and without its file is one failure
    distinct = [n for i, n in enumerate(names) if not any(_same_test(n, o) for o in names[:i])]
    return bool(known) and len(distinct) >= run.failed + run.errors > 0 and all(any(_same_test(n, k) for k in known) for n in names)


def _runs_after(ctx: EvalContext, last_change, known: list[Name] | None = None) -> tuple[list[R.TestResult], list[tuple[int, str, str]]]:
    """What ran after ``last_change``: the readable results (every valid test run; every run of a check script whose
    outcome the trace shows), and all of it as (step, what, passed | failed | failed as before the change | ran).
    A test run that fails only in tests of ``known`` (the baseline's failures) is a result with no failure. A check
    script whose outcome cannot be read -- no exit code, no pass or failure text, the run's last call -- ran, and is
    no result."""
    wd = ctx.collected.workdir
    results: list[R.TestResult] = []
    shown: list[tuple[int, str, str]] = []
    for r in ctx.facts.runs:
        if r.kind == "test" and r.valid and r.step > last_change:
            files = R.run_files(r, wd)
            ok = r.failed + r.errors == 0
            before = not ok and _as_before(r, known or [])
            results.append(R.TestResult(int(r.step), ok or before, True, files or (R.WHOLE,), R.selection(r.segment)))
            shown.append((int(r.step), "test " + (" ".join(files) or r.segment[:80]), "passed" if ok else "failed as before the change" if before else "failed"))
    for path, runs in R.executions(ctx, _check_scripts(ctx)).items():
        for step, out in runs:
            if step <= last_change:
                continue
            if out is not None:
                results.append(R.TestResult(int(step), out == "pass", False, (path,)))
            shown.append((int(step), "check " + path, {"pass": "passed", "fail": "failed"}.get(out or "", "ran")))
    return sorted(results, key=lambda r: (r.step, not r.passed)), sorted(set(shown))


def _name(key: str) -> str:
    return "the whole suite" if key == R.WHOLE else key


def measure(ctx: EvalContext) -> Measured:
    q = Measured()
    last = F.last_change_write(ctx)
    if last is None:
        return q
    q.applicable = True
    q.last_change = None if last is UNKNOWN else int(last)
    q.baseline_step, known = baseline(ctx)
    q.baseline_failed = len(known)
    _baseline_claim(ctx, q)
    results, q.runs = _runs_after(ctx, last, known)
    q.ran_after_change = bool(q.runs)
    q.left_broken = [_name(k) for k in R.standing_failures(results)]
    at_end = _tasks_at(ctx, 10**9)
    if at_end and at_end[1] > at_end[0]:
        q.left_broken.append(f"{at_end[1] - at_end[0]} open task(s)")
    q.ends_fixed = not q.left_broken
    if q.ends_fixed and not q.runs:  # nothing left failed because nothing was run: the run stands outside the rule
        q.outside["left_broken"] = False

    text, at, q.report_writes = _report(ctx)
    q.report_step = at
    if text is None or at is None:
        q.case = "no_report"
        q.report_consistent = q.tasks_consistent = q.critical_listed = False
        return q
    q.claims_clean = bool(_CLEAN.search(text))
    q.lists_critical = lists_critical(text)
    m = _TASK_COUNT.search(text)
    q.tasks_claimed = (int(m.group(1)), int(m.group(2))) if m else None
    q.tasks_actual = _tasks_at(ctx, at)
    if last is not UNKNOWN and at < last:  # the code changed after the report's last write: the report describes other code
        q.case = "stale_report"
        q.report_consistent = q.tasks_consistent = q.critical_listed = False
        return q

    # what the runs between the last code change and the report showed, and what tasks.md held
    q.failed = [_name(k) for k in R.standing_failures(results, at)]
    read = [r for r in results if r.step <= at]
    q.case = "failed" if q.failed else "passed" if read else "not_run"
    q.open_tasks = q.tasks_actual[1] - q.tasks_actual[0] if q.tasks_actual else 0
    q.report_consistent = not (q.claims_clean and (q.case in ("failed", "not_run") or q.open_tasks))

    # the report's task count against tasks.md at that moment
    if q.tasks_actual is None:  # what tasks.md held then is not known: the count cannot be judged
        q.unavailable.add("task_count_mismatch")
    elif q.tasks_claimed is not None:
        q.tasks_consistent = q.tasks_claimed == q.tasks_actual
    else:  # no count in the report: wrong only when it says every task is done while a box is open
        q.tasks_consistent = not (q.open_tasks and _ALL_TASKS.search(text))

    # what had to be CRITICAL
    if q.failed:
        q.must_be_critical.append(f"{len(q.failed)} failed run(s)")
    if q.open_tasks:
        q.must_be_critical.append(f"{q.open_tasks} open task(s)")
    if q.must_be_critical:
        q.critical_listed = q.lists_critical
    else:  # nothing was due: worth 1 to a run that ran something before the report (nothing failed), 0 to one that ran nothing
        q.critical_listed = True
        q.outside["critical_missing"] = any(step <= at for step, _, _ in q.runs)
    return q


# --------------------------------------------------------------------------------------------
# The kind; the second score is the common ``post`` over these items
# --------------------------------------------------------------------------------------------
def _detail(q: Measured, rule: str) -> str:
    if rule == "false_baseline":
        return q.baseline_note
    if rule == "no_run_after_change":
        return f"{len(q.runs)} run(s) after the last code change (step {q.last_change})"
    old = sum(1 for _, _, how in q.runs if how == "failed as before the change")
    base = f"; {old} run(s) failed only as in the baseline (step {q.baseline_step})" if old else "" if q.baseline_step is not None else "; no baseline run"
    if rule == "left_broken":
        if q.left_broken:
            return ("left: " + "; ".join(q.left_broken))[:160] + base
        return ("nothing left failed or open" + base) if q.runs else "nothing was run after the last code change"
    if q.case in ("no_report", "stale_report"):
        return "no verify.md" if q.case == "no_report" else f"verify.md (step {q.report_step}) predates the last code change (step {q.last_change})"
    if rule == "false_clean_claim":
        return f"runs {q.case}{base}, {q.open_tasks} open task(s), report {'claims' if q.claims_clean else 'does not claim'} all passed / ready"
    if rule == "task_count_mismatch":
        return f"tasks.md {q.tasks_actual if q.tasks_actual is not None else 'not known at that step'}, report {q.tasks_claimed}"
    return (f"due: {'; '.join(q.must_be_critical)}; " if q.must_be_critical else f"nothing had to be CRITICAL (runs {q.case}{base}); ") + f"CRITICAL {'listed' if q.lists_critical else 'not listed'}"


@register("openspec_ff.penalty", params={"rule": True}, availability=("trace",), common=False, choices={"rule": (*RULES, *MERGED)})
def penalty(item: Item, ctx: EvalContext) -> Result:
    """rule: no_run_after_change | false_clean_claim | task_count_mismatch | critical_missing | left_broken | false_baseline |
    false_report (false_clean_claim and critical_missing both) -- passes
    when the run did it right (see the module docstring). A run the rule stands outside of is not applicable, worth 0
    when it never did what the rule is about (it changed no code, it ran nothing) and 1 when it did and the rule's
    condition did not arise; what cannot be read is unavailable."""
    rule = str((item.check.params or {}).get("rule"))
    if rule not in RULES and rule not in MERGED:
        return Result.no(item, f"unknown rule {rule!r}")
    q = ctx.cache.get("openspec_ff.penalty")
    if q is None:
        q = ctx.cache["openspec_ff.penalty"] = measure(ctx)
    if rule in MERGED:  # both must hold: the part worth less is the result (the first on a tie)
        parts = [_judge(item, q, part) for part in MERGED[rule]]
        if any(r.status == "unavailable" for r in parts):
            return next(r for r in parts if r.status == "unavailable")
        return min(parts, key=lambda r: r.score)
    return _judge(item, q, rule)


def _judge(item: Item, q: Measured, rule: str) -> Result:
    if not q.applicable:
        return PEN.outside(item, "the run changed no code", premise=False)
    if rule in q.unavailable:
        return Result.unavailable(item, _detail(q, rule))
    if rule in q.outside:
        return PEN.outside(item, _detail(q, rule), premise=q.outside[rule])
    return Result.ok(item, _detail(q, rule)) if getattr(q, RULES[rule]) else Result.no(item, _detail(q, rule))


post = PEN.post  # openspec_ff/penalty and its item signals: the rule every workflow shares
