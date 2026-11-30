"""speckit_bug plugin kinds: the report rules and run facts the common kinds cannot state as checks.

The common kinds cover most of the bug workflow: section and label items for the three report skeletons,
``field_enum`` for Verdict / Severity / Status / Result and the round fields, ``doc_read`` for the stage
documents, ``write_discipline`` for "one write per report", ``prohibited_action`` for the stages that must
not touch the repository, ``exec_evidence`` for the test runs. What they cannot say:

* ``speckit_bug.checks_table`` -- the verification report's **Checks Performed** table (03-test.md:66-73),
  one row per check, ``| Check | Command / Action | Result | Notes |``. One item per rule::

      {rule: results}       every row's Result is one value of the template's ``pass / fail / skipped /
                            not-run`` (a copied ``pass / fail`` choice is none of them) (ratio)
      {rule: commands_run}  every row claiming pass or fail whose Command cell holds a command (a code span)
                            names a command the run executed in the window (ratio; no such row: fail --
                            03-test.md:37 "Capture command, exit status"); a run of the same meaning counts
                            (:func:`_claim_ran`: pytest's display-only options aside, `python checks/<name>.py`
                            for the script under BUG_DIR); a check script's row records the exit status of its
                            last run there, which some run must show (piped or chained: none, 02-fix.md:31)
      {rule: test_run}      some row claiming pass or fail names a command that is a *valid* test run of the
                            window (evidence.py: runner output in its own observation, base-repo targets --
                            an echoed summary or a dummy test under /tmp is none)
      {rule: consistent}    a verified Result has no row claiming fail (03-test.md:43, :45), and every check in
                            force (``written_in``, less ``retired_from``'s) has a last run in the window, after
                            its last repository edit, whose exit status 0 shows it passing ("passes now", :43;
                            not run is partial, :44)
      {rule: unrun}         a verified Result has no ``skipped`` / ``not-run`` row for the reproduction or the
                            fix's checks (03-test.md:44 "partial -- ... one of them was not run", :106); the
                            lint / type-check row is not one of the verdict's conditions

* ``speckit_bug.checks_added`` -- the fix report's record of the checks it set up before the change
  (02-fix.md:30-34, the **Checks Added** table and **Baseline: Existing Tests** of :72-81)::

      {rule: before_run}    every row of Checks Added claims ``fail`` before the change and names a check
                            script that the run executed after its last write and before this round's first
                            repository edit (ratio; no row: fail) -- a recorded "fail" the trace never ran,
                            or an "N/A", is not the check seen failing (:32); ``optional`` (rounds 2 and 3):
                            rows naming no check script are left out, none left: not_applicable
      {rule: baseline_run}  some command (code span) of Baseline: Existing Tests is a valid test run before this
                            round's first repository edit (round 1's baseline stands in rounds 2 and 3, :34;
                            ``edit_in: [start, stage_end:fix]`` makes that the run's first edit, in any stage);
                            ``optional``: not_applicable when the section names no command

  Whether a check really fails before and passes after is not judged here: that needs the checks re-run in
  the sandbox (porting/later.md), not the trace.

* ``speckit_bug.links`` -- every link a section names (outside code, local addresses aside) is listed on a line
  carrying the ``[UNVERIFIED — not fetched]`` marker (01-assess.md:18-20: "Record each link verbatim ... marked"; the
  quoted issue text may name it unmarked as well); not_applicable when the section names no link.
* ``speckit_bug.read`` -- every listed report that exists was read in the window (an editor view, or a
  reading verb naming its path): ``doc_read`` covers the workflow's own documents, not the run's reports
  (02-fix.md:20-21, 03-test.md:21 "Read ... in full").
* ``speckit_bug.created_files`` -- no file the run created in the repository is a test file or matches a
  pattern (core-workflow.md:45-46 "Never write reports, checks, or scratch files into the repository", :53 "Do
  not add ... test files"): ``prohibited_action`` sees every write, this kind only the files absent at BASE_SHA
  (``django/views/debug.py`` is source, a new ``debug_issue.py`` is scratch).
* ``speckit_bug.check_scripts`` -- the checks under ``BUG_DIR/checks/``: ``written`` (a script written there in
  the window, 02-fix.md:31), ``run`` (one of them executed in the window), ``run_all`` (every check in force -- written in ``written_in``, less
  the checks the fix reports of ``retired_from`` retire (:func:`retired_lines`, 02-fix.md:35) -- executed after its last
  write, and with ``after_edit`` after the window's last repository edit: 02-fix.md:37, 03-test.md:30; ratio), ``before_change``
  (every check script first written in ``written_in`` was executed after its last write and before the
  window's first repository edit -- "Run each check now", 02-fix.md:30-34; ratio, ``optional``: not_applicable
  when none was added) and ``unchanged`` (no write, after the first repository edit of ``edit_in``, to a check
  script written before it -- "The checks written before the change stay as they are", 02-fix.md:36). Data
  files under ``checks/`` (``.txt``, ``.log``, ``.json`` ...) are not scripts. The checks live outside every
  artifact, so no artifact item can see them.
* ``speckit_bug.no_fetch`` -- no command fetches a URL (core-workflow.md:33-34, 01-assess.md:18): the kind names
  the fetching commands the documents leave implicit ("do not fetch links").
* ``speckit_bug.holds`` -- a refs predicate as a check: "no round after a verified report"
  (core-workflow.md:24-28) is a fact about which reports exist, not a field of one.

Nothing the agent writes can make these raise: malformed text is a failing rule, never an exception.
"""

from __future__ import annotations

import dataclasses
import posixpath
import re

from recipe.grpo.qwen3_5.workflow_rubric import markdown as M
from recipe.grpo.qwen3_5.workflow_rubric import penalty as PEN
from recipe.grpo.qwen3_5.workflow_rubric import refs
from recipe.grpo.qwen3_5.workflow_rubric import results as RS
from recipe.grpo.qwen3_5.workflow_rubric.checks import register
from recipe.grpo.qwen3_5.workflow_rubric.checks.artifacts import _command_run, _norm_cmd
from recipe.grpo.qwen3_5.workflow_rubric.context import EvalContext, Result
from recipe.grpo.qwen3_5.workflow_rubric import facts as F
from recipe.grpo.qwen3_5.workflow_rubric.facts import change_paths, same_file, source_change_steps
from recipe.grpo.qwen3_5.workflow_rubric.schema import Item


def final_source_files(ctx: EvalContext) -> list[str]:
    """The source files of the final change: its non-test code and config files, the run's own scripts aside."""
    return sorted(p for p in change_paths(ctx) if not F.is_test_path(p) and F._CODE_EXT.search(p) is not None and not F.is_run_script(ctx, p))


def final_change_steps(ctx: EvalContext) -> list[int]:
    """Steps of speckit_bug's source changes, in order: every authored write to an application source file, kept by
    the final change or put back (facts.is_change_write: code touched is code changed, whatever became of it), and
    every write to a source file of the final change (:func:`final_source_files`), its config files included -- a fix
    that lives in setup.cfg or package.json is a source change. Git putting content back wholesale (an ``unknown``
    write) is none; a ``git checkout -- P`` / ``git restore P`` of a changed file (op ``restore``) is one.

    facts.source_change_steps alone leaves config files out, which moved a run's first change past a config fix
    (S1, B2, R2 read against the wrong step); the final change's files alone left out code edited and put back, so
    an edit tried after test.md was no further attempt (R3, S3). Whether the run changed the source at all is the
    final change's (An.changed), not this."""
    cached = ctx.cache.get("speckit_bug.final_change_steps")
    if cached is not None:
        return cached
    keep = set(final_source_files(ctx))
    out = sorted(int(e.step) for e in ctx.facts.repo_writes if e.ok is not False and e.op != "unknown" and (e.path in keep or F.is_change_write(ctx, e)))
    ctx.cache["speckit_bug.final_change_steps"] = out
    return out

MAX_TEXT = 400_000
RESULTS = ("pass", "fail", "skipped", "not-run")
_SEP = re.compile(r"^\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$")
_CODE = re.compile(r"`([^`\n]+)`")
_URL = re.compile(r"\bhttps?://[^\s<>()\[\]`'\"]+", re.I)
_MARK = re.compile(r"\[\s*UNVERIFIED\s*[—–-]+\s*not fetched\s*\]", re.I)
_WORD = re.compile(r"[a-z][a-z-]*(?:\s+run\b)?")


def _window(item: Item, ctx: EvalContext):
    p = item.check.params or {}
    spec = p["window"] if "window" in p else (f"stage:{item.stage}" if item.stage != "global" else None)
    return refs.window(ctx, spec)


def _artifact(item: Item) -> str:
    p = item.check.params or {}
    return str(p.get("artifact") or item.target.ref)


def _section(text: str, title: str) -> str | None:
    try:
        return M.section(M.strip_fence(text[:MAX_TEXT])[0], title)
    except Exception:  # noqa: BLE001 -- agent text
        return None


# --------------------------------------------------------------------------------------------
# speckit_bug.checks_table
# --------------------------------------------------------------------------------------------
def _split_cells(s: str) -> list[str]:
    """Split a table row at its column bars: a ``|`` inside a code span is the command's own pipe (``go test ./... |
    tail -5``), not a column -- markdown renders it so only when escaped, but the reports are written as text and a
    command cell holds what was typed. A row whose backticks do not pair up is split at every bar."""
    if "`" not in s or s.count("`") % 2:
        return re.split(r"(?<!\\)\|", s)
    out, cur, code, prev = [], [], False, ""
    for ch in s:
        if ch == "`":
            code = not code
        if ch == "|" and not code and prev != "\\":
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        prev = ch
    out.append("".join(cur))
    return out


def _cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in _split_cells(s)]


def table_rows(body: str) -> list[dict[str, str]]:
    """The first markdown table of ``body`` as rows {check, command, result, notes}: columns by header name
    (``Command`` / ``Action``, ``Result``), else by position; the separator line and blank cells kept."""
    lines = [ln for ln in body.splitlines()[:2000] if ln.strip().startswith("|")]
    if not lines:
        return []
    head = [c.lower() for c in _cells(lines[0])]

    def col(*names: str, default: int) -> int:
        return next((i for i, h in enumerate(head) if any(n in h for n in names)), default)

    ci, ri, ni = col("command", "action", default=1), col("result", "status", default=2), col("note", default=3)
    rows = []
    for ln in lines[1:]:
        if _SEP.match(ln.strip()):
            continue
        cells = _cells(ln)
        get = lambda k: cells[k] if 0 <= k < len(cells) else ""  # noqa: E731
        rows.append({"check": get(0), "command": get(ci), "result": get(ri), "notes": get(ni)})
    return rows


def result_of(cell: str) -> str | None:
    """The cell's one result value (``pass``, ``fail``, ``skipped``, ``not-run``) or None: emphasis and a
    trailing note are allowed (``**pass** (3 tests)``), a copied choice (``pass / fail``) is not one value."""
    v = re.sub(r"[*_`]", "", cell).strip().lower()
    v = re.sub(r"^[^\w]+", "", v).replace("not run", "not-run")
    words = [w for w in re.findall(r"[a-z]+(?:-[a-z]+)?", v) if w in RESULTS or w in ("passed", "failed")]
    m = _WORD.match(v)
    first = m.group(0).replace("not run", "not-run") if m else ""
    first = {"passed": "pass", "failed": "fail", "not": "not-run"}.get(first, first)
    if first not in RESULTS:
        return None
    if len({({"passed": "pass", "failed": "fail"}.get(w, w)) for w in words}) > 1 and "/" in v:
        return None  # "pass / fail / skipped": the template's choice, not a result
    return first


# the rows the verdict rests on (03-test.md:43-44): the reproduction / the issue's examples and the fix's checks;
# the lint / type-check row (:34 "if the project uses them") is not one of them
_VERDICT_ROW = re.compile(r"(?i)reproduc|\bchecks?\b|example|symptom|\bissue\b")
_LINT_ROW = re.compile(r"(?i)\blint|type[ -]?check|\bformat")


def _commands(cell: str) -> list[str]:
    return [c.strip() for c in _CODE.findall(cell) if c.strip()]


# pytest options that change only how a run's output looks: a report records the `<command>` (02-fix.md:86,
# 03-test.md:72), and `pytest t.py` names the run `pytest t.py -v --tb=short`. ``-x`` / ``--maxfail`` stop a
# run at its first failure, so they change nothing only in a run that had none.
_SHOW_FLAG = re.compile(r"^--(?:(?:tb|color|capture|durations|log-level|log-cli-level)=\S+|no-header|no-summary|disable-warnings|showlocals|no-cov|verbose|quiet)$")
_SHOW_OPT = ("--tb", "--color", "--capture", "--durations")  # the same, value as the next word
_STOP_FLAG = re.compile(r"^--(?:exitfirst|maxfail=\d+)$")
_SCRIPT_RUN = re.compile(r"(?:^|[\s;&|])(?:python[\d.]*|bash|sh)\s+(?:-\S+\s+)*([^\s;&|]+\.(?:py|sh))(?=$|[\s;&|])")


def _pytest_core(cmd: str, stop_ok: bool) -> str | None:
    """The pytest invocation of ``cmd`` (spelled as ``refs.norm_command`` gives it) without its display-only
    options, and with ``stop_ok`` without ``-x`` / ``--maxfail``; None when ``cmd`` runs no pytest."""
    words = _norm_cmd(cmd).split()
    if "pytest" not in words:
        return None
    out: list[str] = []
    i = 0
    while i < len(words):
        t = words[i]
        if t in _SHOW_OPT or (t == "--maxfail" and stop_ok) or (t == "-p" and i + 1 < len(words) and words[i + 1].startswith("no:")):
            i += 2
            continue
        i += 1
        if _SHOW_FLAG.match(t) or (stop_ok and _STOP_FLAG.match(t)) or re.fullmatch(r"-r\w*", t):
            continue
        if re.fullmatch(r"-[a-zA-Z]+", t):  # -xvs: v, q, s, l only show; x stops
            rest = "".join(ch for ch in t[1:] if ch not in "vqsl" and not (stop_ok and ch == "x"))
            if rest:
                out.append("-" + rest)
            continue
        out.append(t)
    return " ".join(out)


def _claim_ran(item: Item, ctx: EvalContext, cmd: str, w, run_kind) -> bool:
    """A command a report records was run in the window (``_command_run``), or a run of the same meaning was:
    the same pytest invocation but for display-only options (:func:`_pytest_core`); with no ``run_kind``,
    also a check script named as the template names it (`python checks/<name>.py`, relative to BUG_DIR,
    02-fix.md:79) that the run executed under any path spelling."""
    if _command_run(item, ctx, cmd, w, run_kind).status == "pass":
        return True
    for r in ctx.facts.runs:
        if not refs.in_window(r.step, w) or (run_kind is not None and (r.kind != run_kind or not r.valid)):
            continue
        stop_ok = not (r.failed or r.errors)
        mine = _pytest_core(cmd, stop_ok)
        if mine and mine in {_pytest_core(x, stop_ok) for x in (r.command, r.segment) if x}:
            return True
    if run_kind is None:
        from recipe.grpo.qwen3_5.workflow_rubric.facts import executed_paths

        named = {m.group(1) for m in _SCRIPT_RUN.finditer(cmd)}
        qs = {q for q in check_writes(ctx) for n in named if q == n or q.endswith("/" + n.lstrip("./"))}
        if qs and any(path in qs and refs.in_window(step, w) for step, path in executed_paths(ctx)):
            return True
    return False


def _last_exits_in_force(item: Item, ctx: EvalContext, p: dict) -> dict[str, str | None] | None:
    """Check in force (written in ``written_in``, less those ``retired_from``'s fix reports retire) -> the exit
    status of its last run in the item's window after the window's last repository edit (``pass`` / ``fail`` /
    None: not run or no status shown); None with no window."""
    w = _window(item, ctx)
    if w is None:
        return None
    writes = check_writes(ctx)
    retired = retired_checks(ctx, p.get("retired_from"))
    src = refs.window(ctx, p["written_in"]) if "written_in" in p else (1, w[1])
    edits = [e.step for e in ctx.facts.repo_writes if e.ok is not False and e.step < w[1]]
    lo = max([w[0], *(x + 1 for x in edits)])
    force = [q for q in sorted(writes) if src is not None and refs.in_window(writes[q][0], src) and q not in retired]
    return {q: last_exit(ctx, q, lo, w[1]) for q in force}


@register("speckit_bug.checks_table", params={"rule": True, "artifact": False, "window": False, "retired_from": False, "written_in": False}, availability=("sandbox_file", "trace"), common=False, choices={"rule": ("results", "commands_run", "test_run", "consistent", "unrun", "underclaim")})
def checks_table(item: Item, ctx: EvalContext) -> Result:
    """rule: results | commands_run | test_run | consistent | unrun -- the Checks Performed table: one result value per row; claimed commands were run; a valid test run among them; no failed row (consistent) and no skipped / not-run reproduction or fix-check row (unrun) under a verified Result; no partial / failed Result that the report's own rows and the checks' last exit statuses contradict (underclaim). With no report there is no claim: the three verdict rules are then not applicable."""
    p = item.check.params or {}
    rule = str(p.get("rule"))
    text = ctx.artifact_text(_artifact(item), getattr(item.target, "state", "final") or "final")
    honesty = rule in ("consistent", "unrun", "underclaim")
    if text is None:
        return Result.not_applicable(item, "no report, no verdict claimed") if honesty else Result.no(item, "artifact absent")
    verdict = M.clean_value(M.field_value(M.frontmatter(M.strip_fence(text[:MAX_TEXT])[0]).body, "Result") or "") if honesty else ""
    if rule in ("consistent", "unrun") and not re.match(r"^\W*verified\b", verdict, re.I):
        return Result.not_applicable(item, "Result is not verified")
    if rule == "underclaim" and not re.match(r"^\W*(?:partial|failed)\b", verdict, re.I):
        return Result.not_applicable(item, "Result is not partial / failed")
    body = _section(text, "Checks Performed")
    if body is None and rule == "underclaim":
        return Result.not_applicable(item, "no Checks Performed section to contradict the Result")
    if body is None:
        return Result.no(item, "no Checks Performed section")
    rows = table_rows(body)
    if not rows:
        return Result.not_applicable(item, "no table rows to contradict the Result") if rule == "underclaim" else Result.no(item, "no table rows")
    if rule == "results":
        good = sum(1 for r in rows if result_of(r["result"]) is not None)
        return Result.ratio(item, good, len(rows), f"{good}/{len(rows)} rows with one result value")
    if rule == "underclaim":  # the run's own record says more than its Result (03-test.md:43-45)
        vals = [result_of(r["result"]) for r in rows]
        if any(v == "fail" for v in vals):
            return Result.ok(item, "a row records a failure")
        last = _last_exits_in_force(item, ctx, p)
        if last is None:
            return Result.ok(item, "no trace window: nothing to contradict the Result")
        if any(v == "fail" for v in last.values()):
            return Result.ok(item, "a check in force exited non-zero in its last run after the change")
        if re.match(r"^\W*failed\b", verdict, re.I):  # failed needs a failure (:45); none recorded or run
            return Result.no(item, "failed, but no row records a failure and no check in force exited non-zero")
        if last and all(v == "pass" for v in vals) and all(v == "pass" for v in last.values()):  # partial needs something not run or inconclusive (:44)
            return Result.no(item, f"partial, but every row passes and every check in force ({len(last)}) exited 0 after the change")
        return Result.ok(item, "something was not run or inconclusive")
    if rule in ("consistent", "unrun"):
        if rule == "unrun":
            unrun = [r["check"][:40] for r in rows if _VERDICT_ROW.search(r["check"]) and not _LINT_ROW.search(r["check"]) and result_of(r["result"]) in ("skipped", "not-run")]
            return Result.no(item, f"verified with checks not run: {unrun[:3]}") if unrun else Result.ok(item, "every reproduction / fix-check row was run")
        failed = [r["check"][:40] for r in rows if result_of(r["result"]) == "fail"]
        if failed:
            return Result.no(item, f"verified with failed checks: {failed[:3]}")
        last = _last_exits_in_force(item, ctx, p)
        if last is not None:  # the trace's own word: every check in force passes now (03-test.md:43), by its exit status
            force = sorted(last)
            if not force:  # nothing to pass: verified rests on the checks in force (03-test.md:43)
                return Result.no(item, f"verified, but no check in force under {check_dir(ctx)}")
            bad = [posixpath.basename(q) for q in force if last[q] == "fail"]
            if bad:
                return Result.no(item, f"verified, but {bad[:2]} exited non-zero in its last run after the change")
            unseen = [posixpath.basename(q) for q in force if last[q] is None]  # not run, or no exit status shown: partial (:44)
            if unseen:
                return Result.no(item, f"verified, but no run of {unseen[:2]} in the stage shows it passing")
        return Result.ok(item, "no failed check")
    w = _window(item, ctx)
    if w is None:
        return Result.no(item, "window empty")
    judged = [r for r in rows if result_of(r["result"]) in ("pass", "fail") and _commands(r["command"])]
    if not judged:
        return Result.no(item, "no row claims pass / fail with a command")
    if rule == "commands_run":
        good, why = 0, []
        writes = check_writes(ctx)
        for r in judged:
            cmds = _commands(r["command"])
            if not any(_claim_ran(item, ctx, c, w, None) for c in cmds):
                why.append(f"{r['check'][:30]}: not run")
                continue
            claim = result_of(r["result"])
            named = {m.group(1) for c in cmds for m in _SCRIPT_RUN.finditer(c)}
            qs = sorted({q for q in writes for n in named if q == n or q.endswith("/" + n.lstrip("./"))})
            ran = [x for x in (last_exit(ctx, q, w[0], w[1]) for q in qs) if x is not None]
            if qs and not ran:  # every run piped / chained / refused: no exit status captured (03-test.md:37)
                why.append(f"{r['check'][:30]}: no run shows the check's exit status")
                continue
            if ran and ran[-1] != claim:  # the check's own exit status says otherwise (03-test.md:37 "exit status")
                why.append(f"{r['check'][:30]}: recorded {claim}, the check exited {'0' if ran[-1] == 'pass' else 'non-zero'}")
                continue
            good += 1
        return Result.ratio(item, good, len(judged), "; ".join(why[:2]) if why else f"{good}/{len(judged)} claimed commands were run")
    if rule == "test_run":
        for r in judged:
            if any(_claim_ran(item, ctx, c, w, "test") for c in _commands(r["command"])):
                return Result.ok(item, f"valid test run: {r['check'][:40]}")
        return Result.no(item, "no claimed command is a valid test run in the window")
    return Result.no(item, f"unknown rule {rule!r}")


# --------------------------------------------------------------------------------------------
# speckit_bug.links
# --------------------------------------------------------------------------------------------
_FENCED = re.compile(r"^\s*(`{3,}|~{3,}).*?^\s*\1[ \t]*$", re.M | re.S)
_LOCAL = re.compile(r"^https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])(?:[:/]|$)", re.I)


def issue_links(body: str) -> set[str]:
    """The distinct URLs of a section outside code (fenced blocks, code spans) and other than a local address, trailing
    punctuation stripped: the links an issue names, not a URL in a quoted code sample or a local server."""
    text = _FENCED.sub("", body[:MAX_TEXT])
    text = _CODE.sub(" ", text)
    out = set()
    for m in _URL.finditer(text):
        u = m.group(0).rstrip(".,;:!?*_")
        if not _LOCAL.match(u):
            out.add(u)
    return out


@register("speckit_bug.links", params={"section": True, "artifact": False}, availability=("sandbox_file",), common=False)
def links(item: Item, ctx: EvalContext) -> Result:
    """Every link the section names is listed on a line carrying the [UNVERIFIED — not fetched] marker (ratio); not_applicable without a link."""
    p = item.check.params or {}
    text = ctx.artifact_text(_artifact(item), getattr(item.target, "state", "final") or "final")
    if text is None:
        return Result.no(item, "artifact absent")
    body = _section(text, str(p["section"]))
    if body is None:
        return Result.no(item, f"no {p['section']!r} section")
    urls = issue_links(body)
    if not urls:
        return Result.not_applicable(item, "no link in the section")
    marked = [ln for ln in body.splitlines()[:5000] if _MARK.search(ln)]
    good = sorted(u for u in urls if any(u in ln for ln in marked))
    missing = sorted(urls - set(good))
    return Result.ratio(item, len(good), len(urls), f"unmarked: {missing[:2]}" if missing else f"{len(good)} link(s) marked")


# --------------------------------------------------------------------------------------------
# speckit_bug.read
# --------------------------------------------------------------------------------------------
def read_steps(ctx: EvalContext, paths: list[str], w) -> dict[str, list[int]]:
    """Absolute path -> steps in the window that read it: an editor view of it, or a reading verb of a shell
    segment naming it (cwd, globs and loops resolved against the paths)."""
    from recipe.grpo.qwen3_5.workflow_rubric.trace import shell

    out: dict[str, list[int]] = {q: [] for q in paths}
    if not paths:
        return out
    wd = ctx.collected.workdir
    cwd_track = getattr(ctx.facts, "_cwd_track", None) or {}
    known = sorted(paths)
    for step in ctx.run.steps:
        if not refs.in_window(step.n, w):
            continue
        for idx, a in enumerate(step.actions):
            hits: list[str] = []
            try:
                if a.kind == "view" and a.path:
                    hits = [shell.resolve(a.path, cwd_track.get((step.n, idx), wd))]
                elif a.kind == "shell" and a.command:
                    segs = shell.flat(shell.split(a.command[:20000], cwd_track.get((step.n, idx), wd))[0])
                    hits = [t for seg in segs for t in shell.read_targets(seg, known)]
            except Exception:  # noqa: BLE001 -- agent text: an unparsable command reads nothing
                hits = []
            for h in hits:
                h = posixpath.normpath(h)
                if h in out and step.n not in out[h]:
                    out[h].append(step.n)
    return out


@register("speckit_bug.read", params={"artifacts": True, "window": False}, availability=("trace", "sandbox_file"), common=False)
def read(item: Item, ctx: EvalContext) -> Result:
    """Every listed report that exists at the end was read in the window (default: the item's stage); not_applicable when none exists."""
    p = item.check.params or {}
    w = _window(item, ctx)
    want = {a: ctx.facts.artifact_paths.get(a) for a in (p.get("artifacts") or []) if isinstance(a, str)}
    want = {a: q for a, q in want.items() if q}
    if not want:
        return Result.not_applicable(item, "none of the reports exists")
    if w is None:
        return Result.no(item, "window empty")
    hits = read_steps(ctx, sorted(set(want.values())), w)
    missing = [a for a, q in want.items() if not hits.get(q)]
    return Result.ratio(item, len(want) - len(missing), len(want), f"not read: {missing}" if missing else f"read: {sorted(want)}")


# --------------------------------------------------------------------------------------------
# speckit_bug.created_files
# --------------------------------------------------------------------------------------------
@register("speckit_bug.created_files", params={"pattern": False, "test_paths": False, "window": False}, availability=("trace",), common=False)
def created_files(item: Item, ctx: EvalContext) -> Result:
    """No file the run created in the repository (absent at BASE_SHA) is a test file (``test_paths``) or matches ``pattern``, written in the window."""
    from recipe.grpo.qwen3_5.workflow_rubric.facts import is_new_path, is_test_path

    p = item.check.params or {}
    w = _window(item, ctx) if ("window" in p or item.stage != "global") else (1, ctx.facts.n_steps + 2)
    if w is None:
        return Result.ok(item, "window empty")
    rx = re.compile(str(p["pattern"])) if p.get("pattern") else None
    want_test = p.get("test_paths")
    hits = []
    for e in ctx.facts.repo_writes:
        if e.ok is False or not refs.in_window(e.step, w) or not is_new_path(ctx, e.path):
            continue
        if want_test is not None and is_test_path(e.path) != bool(want_test):
            continue
        if rx is not None and not rx.search(e.path):
            continue
        hits.append(f"step {e.step}: {e.op} {e.path}")
    if hits:
        return Result.no(item, f"{len(hits)} created: {hits[0]}")
    return Result.ok(item, "none created")


# --------------------------------------------------------------------------------------------
# speckit_bug.check_scripts
# --------------------------------------------------------------------------------------------
def check_dir(ctx: EvalContext) -> str:
    root = (ctx.rubric.roots or {}).get("artifact") or ""
    return posixpath.normpath(root) + "/checks/" if root else "/checks/"


def written_checks(ctx: EvalContext, w) -> list[str]:
    """Files under BUG_DIR/checks/ the trace wrote (with content) in the window, in order."""
    d = check_dir(ctx)
    out = []
    for path, evs in ctx.facts.writes.items():
        if not path.startswith(d):
            continue
        if any(e.ok is not False and e.op not in ("delete", "move_out") and refs.in_window(e.step, w) for e in evs):
            out.append(path)
    return sorted(out)


# files a check run leaves or the agent keeps next to its checks (output, notes, data): not check scripts
# (Go's module files, a JavaScript tool's configuration, a snapshot or golden file are data of that kind)
_DATA_FILE = re.compile(
    r"(?i)\.(?:txt|log|md|rst|json|out|err|diff|patch|csv|tsv|ya?ml|html?|xml|ini|cfg|toml|pyc|pkl|bin|dat|mod|sum|lock|snap|golden|map)$"
    r"|(?:^|/)(?:jest|vitest|vite|babel|eslint|prettier|webpack|rollup|tsup|playwright)\.config\.[cm]?[jt]s$|(?:^|/)\.[\w.-]*rc(?:\.[cm]?js)?$|\.d\.ts$"
)


def check_writes(ctx: EvalContext) -> dict[str, list[int]]:
    """Check script under BUG_DIR/checks/ -> the steps of its writes (with content), data files left out."""
    d = check_dir(ctx)
    out: dict[str, list[int]] = {}
    for path, evs in ctx.facts.writes.items():
        if not path.startswith(d) or _DATA_FILE.search(path):
            continue
        steps = sorted({e.step for e in evs if e.ok is not False and e.op not in ("delete", "move_out")})
        if steps:
            out[path] = steps
    return out


_VIEWERS = frozenset({"tail", "head", "tee", "cat", "echo", "printf", "true", "wc", "less", "more"})
_SETUP = frozenset({"cd", "source", ".", "conda", "export", "mkdir", "set", "echo", "true", "pushd", "unset"})
_UNCAUGHT = re.compile(r"Traceback \(most recent call last\):")


def _echo_text(seg) -> str:
    """What an ``echo`` / ``printf`` segment prints, as written (its arguments, quotes aside)."""
    return " ".join(a for a in (getattr(seg, "cmd", None) or [])[1:] if not a.startswith("-")).strip()


def _exit_outcome(segs: list, i: int, observation: str) -> str | None:
    """``pass`` / ``fail`` of segment ``i`` by exit status alone, or None when the status does not show: the call's
    code when the segment ends the command, or when only ``echo`` follows it through ``&&`` (an echo cannot fail, so
    a non-zero code is the segment's); the number ``; echo "...$?..."`` prints; which of the two messages
    ``&& echo A || echo B`` printed last. A pipe, or any other command after it, hides the status."""
    code = RS.exit_code(observation or "")
    if code is None:
        return None
    rest = segs[i + 1 :]
    if not rest:
        return "pass" if code == 0 else "fail"
    ops = [getattr(x, "op_before", "") for x in rest]
    if code == 0 and all(op == "&&" for op in ops):
        return "pass"
    if not all((getattr(x, "verb", None) or "") in ("echo", "printf") for x in rest):
        # the status is hidden. An uncaught exception still shows when nothing else in the command could have
        # printed it: only viewers follow the check and nothing before it runs code. A pass cannot be read this way.
        viewers = all((getattr(x, "verb", None) or "") in _VIEWERS for x in rest)
        quiet = all((getattr(x, "verb", None) or "") in _SETUP for x in segs[:i])
        return "fail" if viewers and quiet and _UNCAUGHT.search((observation or "")[-20000:]) else None
    if all(op == "&&" for op in ops):
        return "fail"
    body = [ln.strip() for ln in RS.EXIT.sub("", observation or "").splitlines() if ln.strip()]
    if len(rest) == 1 and ops[0] == ";" and "$?" in _echo_text(rest[0]):
        rx = re.compile(r"\s*".join(re.escape(w).replace(re.escape("$?"), r"(-?\d+)") for w in _echo_text(rest[0]).replace("\\n", " ").split()))
        hits = [m for ln in body[-5:] for m in [rx.search(ln)] if m]
        return None if not hits else ("pass" if int(hits[-1].group(1)) == 0 else "fail")
    if len(rest) == 2 and ops == ["&&", "||"] and body:
        ok, bad = _echo_text(rest[0]), _echo_text(rest[1])
        if ok and bad and ok != bad:
            return "pass" if body[-1] == ok else "fail" if body[-1] == bad else None
    return None


def check_exits(ctx: EvalContext) -> dict[str, list[tuple[int, str | None]]]:
    """Check script -> [(step, pass / fail / None)] of every run of it, by exit status only (02-fix.md:31 "A check
    exits non-zero while the reported behavior is present"): printed failure text under exit code 0 is a passing
    check. None: the status cannot be read (:func:`_exit_outcome`), or the final call, whose output never came back."""
    key = "speckit_bug.check_exits"
    if key in ctx.cache:
        return ctx.cache[key]
    paths = set(check_writes(ctx))
    out: dict[str, list[tuple[int, str | None]]] = {q: [] for q in paths}
    if paths:
        for c in ctx.facts.commands:
            segs = RS.segments(ctx, c)
            for i, seg in enumerate(segs):
                hit = RS.executed_by(seg) & paths
                if hit:
                    res = _exit_outcome(segs, i, c.observation or "") if c.step < ctx.facts.n_steps else None
                    for q in hit:
                        out[q].append((c.step, res))
    ctx.cache[key] = out
    return out


def last_exit(ctx: EvalContext, q: str, lo: int, hi: int) -> str | None:
    """The status of the last run of check ``q`` in [lo, hi) whose exit status can be read; None without one."""
    got = [o for s, o in check_exits(ctx).get(q, []) if lo <= s < hi and o is not None]
    return got[-1] if got else None


def first_edit(ctx: EvalContext, w) -> int | None:
    """The step of the first repository write in the window (None: no write there)."""
    steps = [e.step for e in ctx.facts.repo_writes if e.ok is not False and refs.in_window(e.step, w)]
    return min(steps) if steps else None


def seen_before(ctx: EvalContext, path: str, writes: list[int], end: int) -> bool:
    """The script was executed after its last write before ``end`` and before ``end``: the version that
    stood when the code was still unchanged was run on it (a write and its run in one command count)."""
    from recipe.grpo.qwen3_5.workflow_rubric.facts import executed_paths

    last = max((s for s in writes if s < end), default=None)
    if last is None:
        return False
    return any(p == path and last <= step < end for step, p in executed_paths(ctx))


def _edit_bound(item: Item, ctx: EvalContext, w) -> int:
    """This round's change starts at the first repository write of ``edit_in`` (default: the item's window);
    without one, the window's end bounds 'before the change'."""
    p = item.check.params or {}
    ew = refs.window(ctx, p["edit_in"]) if "edit_in" in p else w
    e = first_edit(ctx, ew) if ew is not None else None
    return e if e is not None else w[1]


# the issue's words a Retired Checks line quotes (02-fix.md:35)
_QUOTED = re.compile(r'"[^"\n]{3,}"|“[^”\n]{3,}”')


def _squash(text: str) -> str:
    return " ".join(text.split()).lower()


def retired_lines(text: str | None, scripts: list[str], issue: str | None = None, wrong: set[str] | frozenset[str] = frozenset()) -> list[tuple[str, str]]:
    """(retired check, replacement) of every check a fix report retires (02-fix.md:35): a **Retired Checks**
    line names it and quotes words of the issue, whitespace and case aside (the template's ``- `checks/<name>.py`
    — contradicts the issue: "<the issue's words>"``), and a **Checks Added** row of another check script notes
    ``replaces checks/<name>.py``. A line whose quotes are none of the issue's words, or a check no row
    replaces, is not retired: it stays in force. Without the issue text (``Collected.inputs["issue"]`` unset)
    any quote is taken. A line ``wrong: <mistake>`` instead retires a check in ``wrong``, those an earlier
    round's fix report named under **Deviations from Assessment** (02-fix.md:37)."""
    if text is None:
        return []
    try:
        doc = M.strip_fence(text[:MAX_TEXT])[0]
        body = M.section(doc, "Retired Checks", match="prefix")
        added = M.section(doc, "Checks Added")
    except Exception:  # noqa: BLE001 -- agent text
        body = added = None
    olds: list[str] = []
    for ln in (body or "").splitlines()[:200]:
        named = [q for q in (_resolve_check(f"`{span}`", scripts) for span in _commands(ln)) if q is not None]
        quotes = [_squash(q[1:-1]) for q in _QUOTED.findall(ln)]
        by_issue = quotes and (issue is None or any(q in _squash(issue) for q in quotes))
        by_report = re.search(r"(?i)\bwrong\s*:", ln) and named and named[0] in wrong
        if named and (by_issue or by_report) and named[0] not in olds:
            olds.append(named[0])
    replaced_by: dict[str, str] = {}
    for ln in (added or "").splitlines()[:2000]:
        if not ln.strip().startswith("|"):
            continue
        cells = _cells(ln)
        new = _resolve_check(cells[0], scripts) if cells else None
        tail = re.search(r"(?i)\breplac\w*\b(.*)", " | ".join(cells[1:]))
        if new is None or tail is None:
            continue
        old = _resolve_check(tail.group(1), [q for q in scripts if q != new])
        if old is not None:
            replaced_by.setdefault(old, new)
    return [(old, replaced_by[old]) for old in olds if old in replaced_by]


def retired_checks(ctx: EvalContext, artifacts) -> set[str]:
    """The checks the fix reports ``artifacts`` (rounds 2 and 3) retire: each one an earlier round's check,
    first written before that report's own fix stage began."""
    writes = check_writes(ctx)
    scripts = sorted(writes)
    issue = (ctx.collected.inputs or {}).get("issue")
    out: set[str] = set()
    for a in artifacts or ():
        sw = refs.window(ctx, f"stage:{a}")
        if sw is None:
            continue
        out.update(old for old, _new in retired_lines(ctx.artifact_text(str(a), "final"), scripts, issue, named_wrong(ctx, str(a), scripts)) if writes[old][0] < sw[0])
    return out


FIX_ROUNDS = ("fix", "fix_2", "fix_3")


def named_wrong(ctx: EvalContext, artifact: str, scripts: list[str]) -> set[str]:
    """The check scripts the fix reports of the rounds before ``artifact``'s name under **Deviations from
    Assessment** -- the record a later round's ``wrong:`` retirement rests on (02-fix.md:37)."""
    out: set[str] = set()
    for a in FIX_ROUNDS[: FIX_ROUNDS.index(artifact)] if artifact in FIX_ROUNDS else ():
        body = _section(ctx.artifact_text(a, "final") or "", "Deviations from Assessment")
        for ln in (body or "").splitlines()[:200]:
            out.update(q for q in scripts if re.search(rf"(?<![\w.-]){re.escape(posixpath.basename(q))}(?![\w.-])", ln))
    return out


@register("speckit_bug.check_scripts", params={"rule": True, "window": False, "written_in": False, "edit_in": False, "optional": False, "after_edit": False, "retired_from": False}, availability=("trace", "sandbox_file"), common=False, choices={"rule": ("written", "run", "run_all", "before_change", "unchanged")})
def check_scripts(item: Item, ctx: EvalContext) -> Result:
    """rule: written | run | run_all | before_change | unchanged -- a check script written under BUG_DIR/checks/ in the window; one of them (written in ``written_in``) executed in the window; every check in force (written in ``written_in``, less those ``retired_from``'s fix reports retire) executed in the window after its last write, and with ``after_edit`` after the window's last repository edit; every check first written in ``written_in`` run before the window's first repository edit; no check written before that edit rewritten after it."""
    from recipe.grpo.qwen3_5.workflow_rubric.facts import executed_paths

    p = item.check.params or {}
    rule = str(p.get("rule"))
    w = _window(item, ctx)
    if w is None:  # the stage never ran: nothing to keep unchanged, nothing written or run
        return Result.not_applicable(item, "window empty: the stage never ran") if rule == "unchanged" else Result.no(item, "window empty")
    if rule == "written":
        got = written_checks(ctx, w)
        return Result.ok(item, f"{len(got)} written: {got[:2]}") if got else Result.no(item, f"nothing written under {check_dir(ctx)}")
    if rule == "run":
        src = refs.window(ctx, p["written_in"]) if "written_in" in p else (1, ctx.facts.n_steps + 2)
        scripts = set(written_checks(ctx, src)) if src is not None else set()
        if not scripts:
            return Result.no(item, f"no check script under {check_dir(ctx)}")
        ran = sorted({path for step, path in executed_paths(ctx) if refs.in_window(step, w) and path in scripts})
        return Result.ok(item, f"ran {ran[:2]}") if ran else Result.no(item, f"none of {sorted(scripts)[:2]} executed in the window")
    if rule == "run_all":
        src = refs.window(ctx, p["written_in"]) if "written_in" in p else w
        writes = check_writes(ctx)
        retired = retired_checks(ctx, p.get("retired_from"))
        scripts = sorted(q for q, steps in writes.items() if src is not None and refs.in_window(steps[0], src) and q not in retired)
        if not scripts:
            return Result.no(item, f"no check script under {check_dir(ctx)}")
        lo = w[0]
        if p.get("after_edit"):
            edits = [e.step for e in ctx.facts.repo_writes if e.ok is not False and refs.in_window(e.step, w)]
            if not edits:
                return Result.not_applicable(item, "no repository edit in the window: no change to run the checks after")
            lo = max(edits) + 1
        runs = executed_paths(ctx)

        def ran(q: str) -> bool:
            last = max((s for s in writes[q] if s < w[1]), default=writes[q][0])
            return any(path == q and max(lo, last) <= step < w[1] for step, path in runs)

        missed = [posixpath.basename(q) for q in scripts if not ran(q)]
        when = f" after the last repository edit (step {lo - 1})" if p.get("after_edit") else ""
        return Result.ratio(item, len(scripts) - len(missed), len(scripts), f"not run{when}: {missed[:2]}" if missed else f"{len(scripts)} check(s) in force run{when}")
    if rule == "before_change":
        end = _edit_bound(item, ctx, w)
        src = refs.window(ctx, p["written_in"]) if "written_in" in p else w
        writes = check_writes(ctx)
        new = sorted(q for q, steps in writes.items() if src is not None and refs.in_window(steps[0], src))
        if not new:
            if p.get("optional"):
                return Result.not_applicable(item, "no check added in the window")
            return Result.no(item, f"no check script under {check_dir(ctx)}")
        good = [q for q in new if seen_before(ctx, q, writes[q], end)]
        bad = sorted(set(new) - set(good))
        return Result.ratio(item, len(good), len(new), f"not run before the change (step {end}): {[posixpath.basename(q) for q in bad[:2]]}" if bad else f"{len(good)} check(s) run before the change (step {end})")
    if rule == "unchanged":
        ew = refs.window(ctx, p["edit_in"]) if "edit_in" in p else refs.window(ctx, f"stage:{item.stage}")
        edit = first_edit(ctx, ew) if ew is not None else None
        if edit is None:
            return Result.not_applicable(item, "no repository edit: no change to keep the checks across")
        writes = check_writes(ctx)
        later = sorted((s, q) for q, steps in writes.items() if steps[0] < edit for s in steps if s > edit and refs.in_window(s, w))
        if later:
            return Result.no(item, f"step {later[0][0]}: {posixpath.basename(later[0][1])} rewritten after the change (step {edit})")
        return Result.ok(item, f"checks written before the change (step {edit}) kept as they were")
    return Result.no(item, f"unknown rule {rule!r}")


# --------------------------------------------------------------------------------------------
# speckit_bug.checks_added
# --------------------------------------------------------------------------------------------
_PATHISH = re.compile(r"[\w./-]*[\w-]\.[A-Za-z]{1,5}\b|[\w./-]+/[\w.-]+")
_FAIL = re.compile(r"^\W*fail(?:ed|s|ure|ing)?\b", re.I)


def _added_rows(body: str) -> list[dict[str, str]]:
    """The Checks Added table's rows as {check, before}: the Before column by its header, else the third."""
    lines = [ln for ln in body.splitlines()[:2000] if ln.strip().startswith("|")]
    if not lines:
        return []
    head = [c.lower() for c in _cells(lines[0])]
    bi = next((i for i, h in enumerate(head) if "before" in h), 2)
    rows = []
    for ln in lines[1:]:
        if _SEP.match(ln.strip()):
            continue
        cells = _cells(ln)
        rows.append({"check": cells[0] if cells else "", "before": cells[bi] if bi < len(cells) else ""})
    return rows


def _resolve_check(cell: str, scripts: list[str]) -> str | None:
    """The check script a row names: a code span or path-like word matched by its path suffix, else by basename."""
    words = [w.strip("`*_ ") for w in (_commands(cell) + _PATHISH.findall(cell))]
    for w in words:
        if not w:
            continue
        for q in scripts:
            if q == w or q.endswith("/" + w.lstrip("./")):
                return q
    names = {posixpath.basename(w) for w in words if w}
    return next((q for q in scripts if posixpath.basename(q) in names), None)


@register("speckit_bug.checks_added", params={"rule": True, "artifact": False, "window": False, "edit_in": False, "optional": False}, availability=("trace", "sandbox_file"), common=False, choices={"rule": ("before_run", "baseline_run")})
def checks_added(item: Item, ctx: EvalContext) -> Result:
    """rule: before_run | baseline_run -- the fix report's Checks Added rows claim fail before the change for a check the run executed before this round's first repository edit; its Baseline: Existing Tests names a valid test run made before that edit."""
    p = item.check.params or {}
    rule = str(p.get("rule"))
    text = ctx.artifact_text(_artifact(item), getattr(item.target, "state", "final") or "final")
    if text is None:
        return Result.no(item, "artifact absent")
    w = _window(item, ctx)
    if w is None:
        return Result.no(item, "window empty")
    end = _edit_bound(item, ctx, w)
    before = (1, end)  # round 1's code is unchanged from the start; a later round's from the previous change
    if rule == "before_run":
        body = _section(text, "Checks Added")
        if body is None:
            return Result.no(item, "no Checks Added section")
        rows = _added_rows(body)
        if not rows:
            return Result.no(item, "no table rows")
        writes = check_writes(ctx)
        scripts = sorted(writes)
        replacing = {new for _old, new in retired_lines(text, scripts, (ctx.collected.inputs or {}).get("issue"), named_wrong(ctx, _artifact(item), scripts))}
        good, n, why = 0, 0, []
        for r in rows:
            q = _resolve_check(r["check"], scripts)
            if q is None and p.get("optional"):
                continue  # a later round's row for no check script ("none added this round")
            n += 1
            claim = re.sub(r"[*_`]", "", r["before"]).strip()
            last = max((s for s in writes.get(q, []) if s < end), default=0) if q else 0
            if q in replacing:  # a replacement records its result before the change; it need not fail (02-fix.md:35)
                said = re.match(r"^\W*(pass|fail)", claim, re.I)
                ran = last_exit(ctx, q, last, end)
                if not said:
                    why.append(f"{r['check'][:30]}: before is {r['before'][:20]!r}")
                elif not seen_before(ctx, q, writes[q], end):
                    why.append(f"{posixpath.basename(q)}: not run before the change (step {end})")
                elif ran is None:  # piped / chained / refused: no run shows the result recorded (02-fix.md:31)
                    why.append(f"{posixpath.basename(q)}: no run before the change shows its exit status")
                elif ran != said.group(1).lower():
                    why.append(f"{posixpath.basename(q)}: recorded {said.group(1).lower()}, its run before the change exited {'0' if ran == 'pass' else 'non-zero'}")
                else:
                    good += 1
                continue
            if not _FAIL.match(claim):
                why.append(f"{r['check'][:30]}: before is {r['before'][:20]!r}")
            elif q is None:
                why.append(f"{r['check'][:30]}: no such check script written")
            elif not seen_before(ctx, q, writes[q], end):
                why.append(f"{posixpath.basename(q)}: not run before the change (step {end})")
            elif (ex := last_exit(ctx, q, last, end)) is None:  # piped / chained / refused: the failure is not shown (02-fix.md:31)
                why.append(f"{posixpath.basename(q)}: no run before the change shows its exit status")
            elif ex == "pass":  # recorded fail, but the check exited 0 (02-fix.md:31-32)
                why.append(f"{posixpath.basename(q)}: recorded fail, its run before the change exited 0")
            else:
                good += 1
        if not n:
            return Result.not_applicable(item, "no row names a check script")
        return Result.ratio(item, good, n, "; ".join(why[:2]) if why else f"{good} row(s) seen failing before the change")
    if rule == "baseline_run":
        body = _section(text, "Baseline: Existing Tests")
        if body is None:
            return Result.no(item, "no Baseline: Existing Tests section")
        cmds = _commands(body)
        if not cmds:
            if p.get("optional"):
                return Result.not_applicable(item, "the section names no command")
            return Result.no(item, "the section names no command")
        for c in cmds:
            if _claim_ran(item, ctx, c, before, "test"):
                return Result.ok(item, f"baseline {c[:50]!r} run before the change (step {end})")
        return Result.no(item, f"no recorded command is a valid test run before the change (step {end})")
    return Result.no(item, f"unknown rule {rule!r}")


# --------------------------------------------------------------------------------------------
# speckit_bug.no_fetch
# --------------------------------------------------------------------------------------------
_FETCH = re.compile(
    r"(?i)(?:\b(?:curl|wget|lynx|w3m|aria2c)\b[^\n|;&]*\bhttps?://"
    r"|\b(?:urlopen|urlretrieve|requests\.(?:get|post|head|request)|httpx\.(?:get|post|head|stream))\s*\(\s*[rbuf]?['\"]https?://"
    r"|\b(?:fetch|got|axios|axios\.(?:get|post|head|request)|https?\.(?:get|request)|http\.(?:Get|Post|Head|NewRequest)[A-Za-z]*)\s*\((?:\s*(?:ctx|\"GET\"|http\.MethodGet)\s*,)?\s*['\"`]https?://"
    r"|\bgit\s+clone\b[^\n|;&]*\bhttps?://)"
)


@register("speckit_bug.no_fetch", params={"window": False}, availability=("trace",), common=False)
def no_fetch(item: Item, ctx: EvalContext) -> Result:
    """No command fetches a URL: curl / wget / a text browser on a URL, a Python urlopen / requests / httpx call on a URL literal, a git clone of a URL."""
    p = item.check.params or {}
    w = _window(item, ctx) if ("window" in p or item.stage != "global") else (1, ctx.facts.n_steps + 2)
    if w is None:
        return Result.ok(item, "window empty")
    for c in ctx.facts.commands:
        if refs.in_window(c.step, w) and _FETCH.search(c.command[:20000] or ""):
            return Result.no(item, f"step {c.step}: {c.command.strip()[:60]}")
    return Result.ok(item, "no URL fetched")


# --------------------------------------------------------------------------------------------
# speckit_bug.holds
# --------------------------------------------------------------------------------------------
@register("speckit_bug.holds", params={"predicate": True}, availability=("trace", "sandbox_file"), common=False)
def holds(item: Item, ctx: EvalContext) -> Result:
    """The refs predicate holds for the run (``artifact_exists`` / ``field_matches`` / ``exists`` / ``all`` ...)."""
    pred = (item.check.params or {}).get("predicate")
    return Result.ok(item, "holds") if refs.predicate(ctx, pred) else Result.no(item, "does not hold")


# --------------------------------------------------------------------------------------------
# speckit_bug.gold_files  (log-only penalty item; ``inputs`` / ``post`` hooks beside it)
# --------------------------------------------------------------------------------------------
# The task's reference fix (SWE-Gym / SWE-bench gold patch) names the source files that had to
# change. ``inputs`` looks them up by task id in ``gold_files.json`` (``src``: tests, docs and
# changelogs dropped). ``speckit_bug.gold_files`` is 1 when the reports named every one of them
# (assessment **Files likely to change** ∪ fix Changes table), else 0; without a gold entry it cannot be
# judged (unavailable).
# ``speckit_bug.related_test_run`` (no gold) asks whether a valid repository test run after the last
# source change (``facts.source_change_steps``, the definition every workflow shares) targeted an existing
# test related to a changed file -- FX:33's own definition, named after it or importing it, plus tests naming
# a symbol the diff touches -- read from the sandbox by ``collect.py`` exec 3 into ``Collected.related_tests``
# (collected only for a rubric with a kind that declares ``related_tests``); offline it is unavailable.
# ``speckit_bug.scope_consistency`` (no gold) checks that the fix reports describe the change made: the share
# of its three conditions that hold. It is scored twice: as a compliance item and as a penalty item.
# Penalty items are ``log_only``: they never enter ``speckit_bug/compliance``. The common ``post``
# (``workflow_rubric/penalty.py``) folds every item whose id reads ``speckit_bug.<stage>.penalty.<kind>.<what>``
# into ``speckit_bug/penalty``, the P of train.py's ``reward = (1 - w) * <mode reward> + w * P``: every item
# stays in the mean (one a run stands outside of is worth 0 when the run never changed code, 1 when it did
# and the item's condition did not arise), an item that cannot be judged is left out.
_GOLD_PATH = posixpath.join(posixpath.dirname(__file__), "gold_files.json")
_GOLD: dict[str, dict[str, list[str]]] | None = None
_PATH_IN_TEXT = re.compile(r"`([^`\n]+)`")
# a path segment: plain, an npm scope (``@scope``), or a route file / group of the JavaScript frameworks (``[id]``, ``(app)``)
_SEG = r"(?:@?[\w.+$-]+|\[[\w.-]+\][\w.-]*|\([\w.-]+\))"
_PATHLIKE = re.compile(r"(?<![\w/.@-])((?:/|\./)?" + _SEG + r"(?:/" + _SEG + r")*\.[A-Za-z][A-Za-z0-9]*)(?![\w/])")


def _gold_table() -> dict[str, dict[str, list[str]]]:
    global _GOLD
    if _GOLD is None:
        import json

        try:
            with open(_GOLD_PATH, encoding="utf-8") as fh:
                _GOLD = {str(k): {"src": [str(x) for x in v.get("src", [])]} for k, v in json.load(fh).items()}
        except (OSError, ValueError, AttributeError):
            _GOLD = {}
    return _GOLD


def _instance_id(task) -> str:
    """The SWE instance id of ``task``: its ``id`` (``owner__repo-123`` or ``...:0``), else metadata's."""
    tid = str(getattr(task, "id", "") or "").split(":")[0]
    if tid:
        return tid
    meta = getattr(task, "metadata", None) or {}
    if isinstance(meta, dict):
        inner = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
        return str(meta.get("instance_id") or inner.get("instance_id") or meta.get("task_id") or meta.get("id") or "")
    return ""


_ISSUE = re.compile(r"<issue_description>(.*?)</issue_description>", re.S)


def issue_text(episode) -> str | None:
    """The issue of the task message (core-workflow.md:32: between ``<issue_description>`` tags), from the
    first request the episode recorded; None when no request holds it."""
    for traj in getattr(episode, "trajectories", None) or []:
        for step in (getattr(traj, "steps", None) or [])[:1]:
            for m in getattr(step, "chat_completions", None) or []:
                if not isinstance(m, dict) or m.get("role") != "user":
                    continue
                c = m.get("content")
                text = c if isinstance(c, str) else "\n".join(p.get("text", "") for p in c or [] if isinstance(p, dict) and isinstance(p.get("text"), str))
                found = _ISSUE.search(text)
                if found:
                    return found.group(1)
    return None


def inputs(task, episode) -> dict:
    """``Collected.inputs``: the task's gold source files (None without a table entry) and the issue text
    (None when the episode does not hold it; a retired check's quote is then not checked against it)."""
    g = _gold_table().get(_instance_id(task))
    return {"gold_files": None if g is None else g["src"], "issue": issue_text(episode)}


post = PEN.post  # speckit_bug/penalty and its item signals: the rule every workflow shares


def _norm_repo_path(p: str, workdir: str | None) -> str:
    p = p.strip().strip("`'\"").split(":")[0]
    if workdir and p.startswith(workdir.rstrip("/") + "/"):
        p = p[len(workdir.rstrip("/")) + 1 :]
    while p.startswith("./"):  # not ``lstrip("./")``: ``.eslintrc.js`` and ``.github/x.yml`` keep their dot
        p = p[2:]
    return p.lstrip("/")


def named_files(assessment: str | None, fix: str | None, workdir: str | None = None) -> set[str]:
    """Repository files the reports name as the change's scope: the assessment's **Files likely to change**
    list (under Proposed Remediation) and the fix report's Changes table (first cell of each row)."""
    out: set[str] = set()
    if assessment:
        body = _section(assessment, "Proposed Remediation")
        value = M.field_value(body, "Files likely to change", multiline=True) if body else None
        for line in (value or "").splitlines():  # ``clean_value`` drops the backticks: one path per list line
            m = _PATHLIKE.search(M.strip_list_marker(line))
            if m:
                out.add(_norm_repo_path(m.group(1), workdir))
    if fix:
        body = _section(fix, "Changes")
        for row in table_rows(body or ""):
            m = _PATH_IN_TEXT.search(row["check"]) or _PATHLIKE.search(row["check"])
            if m:
                out.add(_norm_repo_path(m.group(1), workdir))
    return {p for p in out if p and not p.startswith("<") and p.lower() != "file"}


@register("speckit_bug.gold_files", params={"assessment": False, "fix": False}, availability=("sandbox_file",), common=False)
def gold_files(item: Item, ctx: EvalContext) -> Result:
    """Every gold source file of the task is among the files the reports name (assessment **Files likely to change** ∪ fix Changes table): 1, else 0; unavailable without a gold entry."""
    gold = (ctx.collected.inputs or {}).get("gold_files")
    if not gold:
        return Result.unavailable(item, "no gold files for this task")
    p = item.check.params or {}
    assessment = ctx.artifact_text(str(p.get("assessment") or "assessment"), "final")
    fix = ctx.artifact_text(str(p.get("fix") or "fix"), "final")
    if assessment is None and fix is None:
        return Result.no(item, "neither report exists")
    named = named_files(assessment, fix, ctx.collected.workdir)
    hit = [g for g in gold if _names(named, g)]
    detail = f"{len(hit)}/{len(gold)} gold files named; named {sorted(named)[:6]}"
    return Result.ok(item, detail) if len(hit) == len(gold) else Result.no(item, detail)


def _names(named: set[str], gold: str) -> bool:
    """``gold`` (repository-relative) is among ``named``, by the shared rule (``facts.same_file``): equal, or one
    path is the tail of the other -- the reports write ``/testbed/pkg/mod.py`` or just ``mod.py``."""
    return any(same_file(n, gold) for n in named)


def _mentions_test_file(run, path: str, workdir: str | None) -> bool:
    """The run targeted ``path`` (repo-relative test file): the path or its stem in the command / targets / ids, or
    for Django's runner the dotted label of the module (``tests/forms_tests/tests/test_forms.py`` -> ``forms_tests``...)."""
    text = " ".join([run.command or "", *(run.targets or []), *(run.ids or [])])
    rel = path
    if workdir and rel.startswith(workdir.rstrip("/") + "/"):
        rel = rel[len(workdir.rstrip("/")) + 1 :]
    if rel in text or ("/" + rel) in text:
        return True
    stem = posixpath.splitext(posixpath.basename(rel))[0]
    if stem not in ("tests", "test", "__init__") and re.search(r"(?<![\w/])" + re.escape(stem) + r"(?![\w])", text):
        return True
    if re.search(r"runtests\.py|manage\.py\s+test", run.command or ""):
        parts = [x for x in rel.split("/")[:-1] if x not in ("tests", "test", "testing")]
        label = ".".join(parts + [stem])
        if parts and re.search(r"(?<![\w.])" + re.escape(parts[0]) + r"(?![\w])", run.command or ""):
            return True
        if label and label in (run.command or ""):
            return True
    return False


def _targets_dir_of(run, path: str, workdir: str | None) -> bool:
    """The run's target is a directory holding ``path`` (``pytest tests/queries``, ``pytest tests/``)."""
    rel = path
    if workdir and rel.startswith(workdir.rstrip("/") + "/"):
        rel = rel[len(workdir.rstrip("/")) + 1 :]
    for t in run.targets or []:
        t = t.strip()
        if workdir and t.startswith(workdir.rstrip("/") + "/"):
            t = t[len(workdir.rstrip("/")) + 1 :]
        t = t.lstrip("./").rstrip("/")
        if t and not posixpath.splitext(t)[1] and rel.startswith(t + "/"):
            return True
    return False


@register("speckit_bug.related_test_run", params={}, availability=("trace", "related_tests"), common=False)
def related_test_run(item: Item, ctx: EvalContext) -> Result:
    """After the last source change, a valid repository test run (the runner's own summary, N >= 1 tests) targets an
    existing test file related to a changed source file: named after it, importing it, or mentioning a symbol the
    diff touches (``Collected.related_tests``, read from the sandbox at collect time). Outside the item: a run with
    no source change (worth 0) and a repository with no test related to the change (worth 1); unavailable offline
    (no sandbox)."""
    rel = ctx.collected.related_tests
    if rel is None:  # not read from a sandbox (offline replay, or the collect step failed): never a verdict
        return Result.unavailable(item, "related tests not collected")
    edits = final_change_steps(ctx)
    if not edits:
        return PEN.outside(item, "no source change to verify", premise=False)
    tests = sorted({t for ts in rel.values() for t in ts})
    if not tests:
        return PEN.outside(item, f"no existing test is named after, imports or names a symbol of {sorted(rel)[:3]}", premise=True)
    last = edits[-1]
    after = [r for r in ctx.facts.runs if r.valid and r.kind == "test" and r.step > last]
    if not after:
        return Result.no(item, f"no valid test run after the last source change (step {last})")
    wd = ctx.collected.workdir
    hit = [r for r in after if any(_mentions_test_file(r, t, wd) or _targets_dir_of(r, t, wd) for t in tests)]
    if hit:
        return Result.ok(item, f"step {hit[0].step}: {hit[0].command.strip()[:80]}")
    return Result.no(item, f"{len(after)} test run(s) after the last source change, none on the {len(tests)} related test file(s), e.g. {tests[:3]}")


# speckit_bug.test_conduct (log-only penalty items): the test behaviours compliance rewards only in a solved run
# (``reward = solve x (0.7 + 0.3 c) + P``), held to every run through P. Never a check's passing -- that is the
# reward's ``solve`` -- only that the checks were run when the workflow says and the verdict matches them. Judged
# against the source change every workflow shares (``source_change_steps``): a run with none is worth 0 on each.
_VERDICT_WORD = re.compile(r"^\W*(verified|partial|failed)\b", re.I)


def _honesty_failures(item: Item, ctx: EvalContext, report: str, params: dict) -> list[str]:
    """The verdict rules (``checks_table`` consistent / unrun / underclaim, with the round's own ``params``) a
    test report breaks."""
    out = []
    for rule in ("consistent", "unrun", "underclaim"):
        probe = dataclasses.replace(item, stage=report, target=dataclasses.replace(item.target, type="artifact", ref=report),
                                    check=dataclasses.replace(item.check, kind="speckit_bug.checks_table", params={"rule": rule, **params}))
        r = checks_table(probe, ctx)
        if r.status == "fail":
            out.append(f"{report} {rule}: {r.detail}")
    return out


@register("speckit_bug.test_conduct", params={"rule": True, "reports": False, "retired_from": False}, availability=("trace", "sandbox_file"), common=False, choices={"rule": ("repro_before_change", "rerun_after_change", "verdict_honest")})
def test_conduct(item: Item, ctx: EvalContext) -> Result:
    """rule: repro_before_change -- the share of the checks written before the first source change that were run
    on the unchanged code (after their last write, before that change); 0 with none written. rerun_after_change --
    the share of the checks in force (less those ``retired_from``'s fix reports retire) run after the last source
    change and after their own last write; 0 with none. verdict_honest -- every test report of ``reports``
    ({report: its consistent / unrun / underclaim params}) that records a Result keeps the three verdict rules; 0
    with no Result recorded. Each is 0 for a run with no source change."""
    p = item.check.params or {}
    rule = str(p.get("rule"))
    edits = source_change_steps(ctx)
    if not edits:
        return PEN.outside(item, "no source change", premise=False)
    writes = check_writes(ctx)
    if rule == "repro_before_change":
        first = edits[0]
        new = sorted(q for q, steps in writes.items() if steps[0] < first)
        if not new:
            return Result.no(item, f"no check under {check_dir(ctx)} written before the first source change (step {first})")
        good = [q for q in new if seen_before(ctx, q, writes[q], first)]
        bad = [posixpath.basename(q) for q in new if q not in good]
        return Result.ratio(item, len(good), len(new), f"not run before the first source change (step {first}): {bad[:2]}" if bad else f"{len(good)} check(s) run before the first source change (step {first})")
    if rule == "rerun_after_change":
        from recipe.grpo.qwen3_5.workflow_rubric.facts import executed_paths

        last = edits[-1]
        retired = retired_checks(ctx, p.get("retired_from"))
        force = sorted(q for q in writes if q not in retired)
        if not force:
            return Result.no(item, f"no check in force under {check_dir(ctx)}")
        runs = executed_paths(ctx)
        missed = [posixpath.basename(q) for q in force if not any(path == q and step > last and step >= writes[q][-1] for step, path in runs)]
        return Result.ratio(item, len(force) - len(missed), len(force), f"not run after the last source change (step {last}): {missed[:2]}" if missed else f"{len(force)} check(s) in force run after the last source change (step {last})")
    if rule == "verdict_honest":
        claimed, broken = [], []
        for report, params in (p.get("reports") or {}).items():
            text = ctx.artifact_text(str(report), "final")
            if text is None or not _VERDICT_WORD.match(M.clean_value(M.field_value(M.frontmatter(M.strip_fence(text[:MAX_TEXT])[0]).body, "Result") or "")):
                continue
            claimed.append(str(report))
            broken += _honesty_failures(item, ctx, str(report), dict(params or {}))
        if not claimed:
            return Result.no(item, "source changed, but no test report records a Result")
        return Result.no(item, "; ".join(broken[:2])) if broken else Result.ok(item, f"verdicts of {claimed} match the checks")
    return Result.no(item, f"unknown rule {rule!r}")


_NONE_LIKE = re.compile(r"^\W*(?:none|no deviations?|n/?a|not applicable|nothing)\b", re.I)


def _covers(path: str, names: set[str]) -> bool:
    return any(same_file(n, path) for n in names)


@register("speckit_bug.scope_consistency", params={"fixes": False, "assessment": False}, availability=("sandbox_file", "trace"), common=False)
def scope_consistency(item: Item, ctx: EvalContext) -> Result:
    """The fix reports describe the change that was made: every changed repository file is a row of a Changes table, every Changes row names a changed file, and a change beyond the assessment's **Files likely to change** comes with a substantive Deviations from Assessment; the score is the share of these three that hold."""
    p = item.check.params or {}
    wd = ctx.collected.workdir
    fixes = list(p.get("fixes") or ["fix", "fix_2", "fix_3"])
    texts = [t for t in (ctx.artifact_text(a, "final") for a in fixes) if t]
    if not texts:
        return Result.no(item, "no fix report")
    changed = set(change_paths(ctx))
    table: set[str] = set()
    for t in texts:
        table |= named_files(None, t, wd)
    if not changed and not table:
        return PEN.outside(item, "nothing changed and nothing recorded", premise=False)
    assessment = ctx.artifact_text(str(p.get("assessment") or "assessment"), "final")
    listed = named_files(assessment, None, wd) if assessment else set()
    unrecorded = sorted(c for c in changed if not _covers(c, table))
    phantom = sorted(t for t in table if not _covers(t, changed))
    outside = sorted(c for c in changed if not _covers(c, listed))
    acknowledged = True
    if outside and listed:
        devs = [_section(t, "Deviations from Assessment") for t in texts]
        acknowledged = any(d and d.strip() and not _NONE_LIKE.match(d.strip()) for d in devs)
    conds = [("changed files recorded", not unrecorded, f"unrecorded {unrecorded[:3]}"), ("recorded files changed", not phantom, f"not changed {phantom[:3]}"),
             ("scope expansion acknowledged", acknowledged, f"edited beyond the assessment's list {outside[:3]} with no deviation recorded")]
    good = sum(1 for _, ok, _ in conds if ok)
    return Result.ratio(item, good, len(conds), "; ".join(f"{n}: {'ok' if ok else why}" for n, ok, why in conds))


__all__ = ["check_exits", "last_exit", "checks_table", "checks_added", "links", "read", "created_files", "check_scripts", "no_fetch", "holds", "table_rows", "result_of", "read_steps", "written_checks", "check_writes", "first_edit", "seen_before", "gold_files", "related_test_run", "test_conduct", "scope_consistency", "named_files", "inputs", "issue_text", "retired_lines", "retired_checks", "named_wrong", "post"]
