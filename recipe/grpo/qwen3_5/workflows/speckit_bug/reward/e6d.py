"""speckit_bug rubric for the E6d documents: one plugin kind, ``speckit_bug.e6d``, one rule per item.

The rubric (``rubric.yaml``, written by ``build_rubric.py``) has one item per thing to verify, not one per sentence
of the documents, in three axes plus the prohibitions:

    form      (category F)  the three reports exist and keep their structure           A1-A6 F1-F7 T1-T4 W1
    behaviour (category E)  what the run did, read from the trace, reports or not       B1-B9
    content   (category A)  what the reports say is true, and they were written in      C1-C7 S1-S4
                            the order the work was done
    forbidden (category R)  never part of a mean: each one broken takes a deduction     R1-R6

Rules of thumb every item follows:

* order is read against the source changes (``facts.source_change_steps``), not against stages: "before the first
  source change", "after the last source change";
* a step the run never reached scores 0, never "not applicable": a run that stops early must not outscore one that
  went on. ``not_applicable`` is kept for a condition that did not arise in a run that did the work (no second
  attempt, an issue without an example);
* ``unavailable`` (left out of the mean) only when the trace cannot say: a report that exists with no write the trace
  shows, a change the diff shows and the trace does not.

A *check* is what the documents call one (bugfix-workflow.md "Reports"): a script under ``BUG_DIR/checks/``, or a test
the run added to an existing repository test module (read from the final patch). A check *run* is a command of its
own: the script executed (outcome by exit status), or a valid runner run that names the added test (or its added
class). A *whole* run is a valid runner run of existing test files with nothing narrowing it (``-k``, ``::``, a
``Class`` or ``Class.method`` label, ``-x``).

Nothing the agent writes can make a rule raise: the engine turns an exception into a failed item.
"""

from __future__ import annotations

import posixpath
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric import evidence as E
from recipe.grpo.qwen3_5.workflow_rubric import facts as F
from recipe.grpo.qwen3_5.workflow_rubric import markdown as M
from recipe.grpo.qwen3_5.workflow_rubric import penalty as PEN
from recipe.grpo.qwen3_5.workflow_rubric import results as RS
from recipe.grpo.qwen3_5.workflow_rubric.checks import register
from recipe.grpo.qwen3_5.workflow_rubric.context import UNKNOWN, EvalContext, Result
from recipe.grpo.qwen3_5.workflow_rubric.schema import Item

from . import checks as K

MAX_TEXT = 400_000
REPORTS = ("assessment", "fix", "test")
DOC = {"assessment": "AS", "fix": "FX", "test": "TS"}
WRITES = frozenset({"create", "overwrite", "append", "edit", "unknown", "move_in"})
READ_MIN = 0.2  # fingerprint coverage that counts as having read a stage document

_SEP = re.compile(r"^\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$")
_PLACEHOLDER = re.compile(r"<[^<>\n]{3,}>")
_NONE = re.compile(r"^\W*(?:none|no\b|n/?a|not applicable|nothing|empty|-+\s*$|$)", re.I)
_ASSERT = re.compile(r"\bassert|\.assert\w+\(|raises\(|warns\(|==|\bexpected\b")
_SKIP_DECORATOR = re.compile(r"^\s*@.*\b(?:skip\w*|xfail)\b")
_SKIP_CALL = re.compile(r"\b(?:pytest\.(?:skip|xfail)|self\.skipTest|unittest\.skip\w*)\s*\(|\braise\s+(?:unittest\.)?SkipTest\b")
_ANY_DEF = re.compile(r"^\s*(?:async\s+)?def\s+\w+|^\s*class\s+\w+")


def _skips_existing(lines: list[str]) -> bool:
    """A skip / xfail the patch puts on a test the file already had: a decorator above a ``def`` or ``class`` line
    that is not itself added, or a skip call inside a function that is not. One on a test the patch adds, or the
    word in a comment, is none."""
    for n, ln in enumerate(lines):
        if not ln.startswith("+") or ln.startswith("+++"):
            continue
        body = ln[1:]
        if body.lstrip().startswith("#"):
            continue
        if _SKIP_DECORATOR.match(body):
            for nxt in lines[n + 1 :]:
                if nxt.startswith("-") or not nxt[1:].strip() or nxt[1:].lstrip().startswith(("@", "#")):
                    continue
                if _ANY_DEF.match(nxt[1:]) and not nxt.startswith("+"):
                    return True
                break
        elif _SKIP_CALL.search(body):
            for prev in reversed(lines[:n]):
                if prev.startswith("@@"):
                    return True  # the enclosing function starts above the hunk: it was there before
                if not prev.startswith("-") and _ANY_DEF.match(prev[1:]):
                    if not prev.startswith("+"):
                        return True
                    break
    return False
_DEF = re.compile(r"^(\s*)(?:async\s+)?def\s+(test\w*)")
_CLS = re.compile(r"^(\s*)class\s+(\w+)")
_HUNK = re.compile(r"^@@[^@]*@@\s*(.*)$")
_STOP_OPT = re.compile(
    r"^(?:-[a-wyzA-Z]*x[a-zA-Z]*|--exitfirst|--maxfail(?:=\d+)?|--failfast|--lf|--last-failed|--ff|--failed-first|--sw|--stepwise"
    r"|-failfast|--bail(?:=\d+)?)$"  # go test -failfast; jest / vitest --bail
)
_PY = re.compile(r"^(?:python|pypy)[0-9.]*$")
_RUNNER_SCRIPT = re.compile(r"(?:^|/)(?:runtests\.py|manage\.py|setup\.py|conftest\.py|tox|pytest|py\.test|test)$")

# Go and JavaScript / TypeScript test modules (the Python reading above is left as it was; a test file's language is
# its extension). Go: a ``func TestXxx(t *testing.T)`` -- or a testify suite method ``func (s *S) TestXxx()`` -- is a
# test; ``t.Skip`` skips one. jest / vitest / mocha: ``it('title', ...)`` / ``test('title', ...)`` is a test named by
# its title; ``it.skip`` / ``xit`` / ``it.todo`` (and ``describe.skip`` / ``xdescribe``) skip one.
_GO_FUNC = re.compile(r"^func\s+(?:\(\s*(?:\w+\s+)?\*?\s*\w+(?:\[[^\]]*\])?\s*\)\s*)?(\w+)\s*[\[(]")
_GO_TEST = re.compile(r"^Test(?:$|[^a-z]\w*$)")
_GO_SKIP = re.compile(r"\.Skip(?:f|Now)?\s*\(")
_JS_DEF = re.compile(r"""^\s*(?P<kind>x?(?:it|test|describe))(?P<mods>(?:\.\w+)*)\s*\(\s*(?P<q>['"`])(?P<title>(?:\\.|(?!(?P=q)).)+)(?P=q)""")
_JS_SKIPPED = frozenset({"skip", "todo"})
_ASSERT_GO = re.compile(
    r"\b(?:t|b|s|suite)\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\b|\b(?:assert|require)\.\w+\(|reflect\.DeepEqual|cmp\.Diff|==|!=|\bexpected\b|\bwant\b"
)
_ASSERT_JS = re.compile(r"\bexpect\s*\(|\bassert(?:\.\w+)?\s*\(|==|!=|\bexpected\b")
_ASSERT_BY_LANG = {"py": _ASSERT, "go": _ASSERT_GO, "js": _ASSERT_JS}
_OTHER_RUN = frozenset({"go", "node", "tsx", "ts-node", "bun", "deno"})  # a Go / JS program run, not a test runner
_JS_EVAL = frozenset({"-e", "--eval", "-p", "--print"})
# everyday words of Go / JS code, left out when matching a Go / JS program against the issue's code (Python's run keeps _COMMON)
_GO_JS_COMMON = frozenset("""func package main string error return const struct interface type import println printf errorf sprintf
range defer make append function console async await export default require module exports undefined null this class then catch
true false self none data value values result expected actual name test tests""".split())


def _lang(path: str) -> str:
    """The language a test file is read in: ``go``, ``js`` (JavaScript / TypeScript) or ``py`` (everything else)."""
    if path.endswith(".go"):
        return "go"
    if re.search(r"\.[cm]?[jt]sx?$", path):
        return "js"
    return "py"


def _js_def(body: str) -> tuple[str, str, bool] | None:
    """(kind it / test / describe, title, skipped) of a jest / vitest / mocha definition line, or None."""
    m = _JS_DEF.match(body)
    if not m:
        return None
    kind = m.group("kind")
    mods = {x for x in m.group("mods").split(".") if x}
    return kind.lstrip("x"), re.sub(r"\\(.)", r"\1", m.group("title")), kind.startswith("x") or bool(mods & _JS_SKIPPED)


def _test_names(lines: list[str], lang: str) -> set[str]:
    """The tests the lines define (skipped ones too): Go test functions, jest / vitest ``it`` / ``test`` titles."""
    out: set[str] = set()
    for ln in lines:
        if lang == "go":
            m = _GO_FUNC.match(ln)
            if m and _GO_TEST.match(m.group(1)):
                out.add(m.group(1))
        elif lang == "js":
            d = _js_def(ln)
            if d and d[0] != "describe":
                out.add(d[1])
    return out


def _skips_existing_other(lines: list[str], lang: str) -> bool:
    """:func:`_skips_existing` for Go and JS / TS. Go: a ``t.Skip`` the patch adds inside a test function it did not
    add. JS: a definition the patch turns into a skipped one (``it('x'`` -> ``it.skip('x'`` / ``xit('x'``, a
    ``describe`` likewise) -- the same title defined, not skipped, on a line the patch removed."""
    if lang == "go":
        for n, ln in enumerate(lines):
            if not ln.startswith("+") or ln.startswith("+++") or ln[1:].lstrip().startswith("//") or not _GO_SKIP.search(ln[1:]):
                continue
            for prev in reversed(lines[:n]):
                if prev.startswith("@@"):
                    return True  # the enclosing function starts above the hunk: it was there before
                if not prev.startswith("-") and _GO_FUNC.match(prev[1:]):
                    if not prev.startswith("+"):
                        return True
                    break
        return False
    removed = {(d[0], d[1]) for ln in lines if ln.startswith("-") and not ln.startswith("---") for d in [_js_def(ln[1:])] if d and not d[2]}
    for ln in lines:
        if ln.startswith("+") and not ln.startswith("+++"):
            d = _js_def(ln[1:])
            if d and d[2] and (d[0], d[1]) in removed:
                return True
    return False
_EXAMPLE = re.compile(r"```|>>>|Traceback \(most recent call last\)|^\s{4,}\S.*(?:\(|=)|^\s*(?:\$|In \[\d+\]:)\s", re.M)
_GO_BACK = {"ex": {"fail"}, "ck": {"fail"}, "eb": {"fail", "no-check", "wrong-check"}, "reg": {"fail"}}
_ALLOWED = {
    "ex": {"pass", "fail", "not-run", "no-example"},
    "ck": {"pass", "fail", "not-run"},
    "eb": {"pass", "fail", "no-check", "wrong-check", "cannot-check"},
    "reg": {"pass", "fail", "skipped", "not-run"},
}
_GAP = {"not-run", "no-check", "wrong-check", "cannot-check", "skipped"}
_STRAY = re.compile(r"(?i)(?:^|/)(?:assessment|fix|test|notes?|summary|report)\.md$|\.(?:orig|rej|bak|backup|swp)$|~$")
SECTIONS = {
    "assessment": ("Report", "Expected Behaviors", "Existing Tests", "Checks", "Open Questions"),
    "fix": ("Summary", "Changes", "Checks", "Existing Tests", "Deviations from Assessment"),
    "test": ("Summary", "Checks Performed", "Output Excerpts"),
}
SECOND_FIELDS = ("First verification found", "Changes", "Checks added or corrected", "Checks after the change", "Baseline added", "Existing tests after the change", "Deviations")


# --------------------------------------------------------------------------------------------
# Text helpers (agent text: every one returns a value, never raises on malformed input)
# --------------------------------------------------------------------------------------------
def _body(text: str | None) -> str:
    try:
        return M.strip_fence((text or "")[:MAX_TEXT])[0]
    except Exception:  # noqa: BLE001
        return (text or "")[:MAX_TEXT]


def _raw_section(text: str | None, title: str) -> str | None:
    """A template section found by its ``## `` line alone. A report that quotes the issue inside a code fence can
    leave the fences unbalanced (the issue's own ``` closes the report's), and the markdown reader then sees every
    later heading as code; the template's own section titles are still the report's sections."""
    body = (text or "")[:MAX_TEXT]
    m = re.search(r"(?m)^##[ \t]+" + re.escape(title) + r"[^\n]*\n", body)
    if not m:
        return None
    nxt = re.search(r"(?m)^##[ \t]+(?!#)", body[m.end() :])
    return body[m.end() : m.end() + nxt.start()] if nxt else body[m.end() :]


def _section(text: str | None, title: str) -> str | None:
    try:
        got = M.section(_body(text), title, match="prefix")
    except Exception:  # noqa: BLE001
        got = None
    if got is None or not got.strip():
        raw = _raw_section(text, title)
        if raw is not None and raw.strip():
            return raw
    return got


def _field(text: str | None, label: str) -> str | None:
    try:
        return M.field_value(_body(text), label)
    except Exception:  # noqa: BLE001
        return None


def _cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


def _rows(body: str | None) -> list[list[str]]:
    """The data rows of the first markdown table of ``body`` (header and separator dropped)."""
    lines = [ln for ln in (body or "").splitlines()[:2000] if ln.strip().startswith("|")]
    return [_cells(ln) for ln in lines[1:] if not _SEP.match(ln.strip())]


def _plain(cell: str) -> str:
    return re.sub(r"[`*]", "", cell or "").strip()


def _filled(cell: str) -> bool:
    c = _plain(cell)
    return bool(c) and not _PLACEHOLDER.fullmatch(c)


def _claim(cell: str) -> str | None:
    """``pass`` / ``fail`` a table cell states first; None for neither or for a copied ``pass / fail`` choice."""
    c = _plain(cell).lower()
    m = re.match(r"\W*(pass|fail)(?:ed|es|s|ing)?\b", c)
    if not m:
        return None
    other = "fail" if m.group(1) == "pass" else "pass"
    return None if re.match(rf"\W*{m.group(1)}\w*\s*/\s*{other}", c) else m.group(1)


def _result_word(cell: str) -> str:
    c = _plain(cell).lower()
    m = re.match(r"\W*([a-z]+(?:-[a-z]+)?)", c)
    return m.group(1) if m else ""


def _norm(s: str) -> str:
    s = (s or "").replace("\\|", "|").translate({0x201C: '"', 0x201D: '"', 0x2018: "'", 0x2019: "'", 0x2014: "-", 0x2013: "-"})
    return re.sub(r"\s+", " ", re.sub(r"[`*_\\]", "", s)).strip().lower()


_TEMPLATE_CACHE: dict[str, tuple[str, ...]] = {}


def template_placeholders(report: str) -> tuple[str, ...]:
    """The ``<...>`` placeholders of the report's template in its stage document (the fenced ``markdown`` blocks)."""
    if report not in _TEMPLATE_CACHE:
        name = {"assessment": "01-assess.md", "fix": "02-fix.md", "test": "03-test.md"}[report]
        out: list[str] = []
        try:
            text = (Path(__file__).resolve().parent.parent / "docs" / "stages" / name).read_text(encoding="utf-8")
            for block in re.findall(r"```markdown\n(.*?)```", text, re.S):
                out += [_norm(p) for p in _PLACEHOLDER.findall(block) if len(p) >= 6]
        except OSError:
            pass
        _TEMPLATE_CACHE[report] = tuple(dict.fromkeys(out))
    return _TEMPLATE_CACHE[report]


# --------------------------------------------------------------------------------------------
# The patch: tests the run added to existing test modules, and what it did to existing tests
# --------------------------------------------------------------------------------------------
def patch_blocks(patch: str | None):
    """(repository-relative path, the file's diff block, new file) of every file of the patch."""
    for blk in re.split(r"(?m)^(?=diff --git )", patch or ""):
        m = re.match(r"diff --git a/(\S+) b/(\S+)", blk)
        if m:
            head = blk.split("\n@@", 1)[0]
            yield m.group(2), blk, "new file mode" in head


def added_tests(patch: str | None) -> list[tuple[str, str | None, str, bool]]:
    """(test file, enclosing class or None, test name, the class is new) of every test function the patch adds to
    a test module that existed before the run."""
    out = []
    for path, blk, new in patch_blocks(patch):
        if new or not F.is_test_path(path):
            continue
        lang = _lang(path)
        if lang != "py":  # Go / JS: no enclosing class (a suite method or a describe block is run by its own name)
            added = [ln[1:] for ln in blk.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
            names = []
            for ln in added:
                if lang == "go":
                    m = _GO_FUNC.match(ln)
                    if m and _GO_TEST.match(m.group(1)):
                        names.append(m.group(1))
                else:
                    d = _js_def(ln)
                    if d and d[0] != "describe" and not d[2]:
                        names.append(d[1])
            out += [(path, None, nm, False) for nm in dict.fromkeys(names)]
            continue
        cls: str | None = None
        new_cls: set[str] = set()
        for line in blk.splitlines():
            h = _HUNK.match(line)
            if h:
                c = _CLS.match(h.group(1))
                cls = c.group(2) if c else None
                continue
            if not line or line[0] not in "+ " or line.startswith("+++"):
                continue
            body = line[1:]
            c = _CLS.match(body)
            if c and not c.group(1):
                cls = c.group(2)
                if line[0] == "+":
                    new_cls.add(cls)
                continue
            d = _DEF.match(body)
            if d:
                if not d.group(1):
                    cls = None
                if line[0] == "+":
                    out.append((path, cls if d.group(1) else None, d.group(2), bool(d.group(1)) and cls in new_cls))
    return out


def test_edits(patch: str | None) -> dict[str, set[str]]:
    """Existing test file -> what the patch did to the lines it had: ``removed`` (a test function gone or renamed),
    ``skip`` (a skip / xfail added), ``fewer`` (fewer asserting lines than before), ``assert`` (an asserting line
    changed or removed), ``other`` (other lines only). A file with additions only is left out."""
    out: dict[str, set[str]] = {}
    for path, blk, new in patch_blocks(patch):
        if new or not F.is_test_path(path):
            continue
        lines = blk.splitlines()
        minus = [ln[1:] for ln in lines if ln.startswith("-") and not ln.startswith("---") and ln[1:].strip()]
        plus = [ln[1:] for ln in lines if ln.startswith("+") and not ln.startswith("+++") and ln[1:].strip()]
        if not minus:
            continue
        kinds: set[str] = set()
        lang = _lang(path)
        if lang == "py":
            gone = {m.group(2) for ln in minus for m in [_DEF.match(ln)] if m} - {m.group(2) for ln in plus for m in [_DEF.match(ln)] if m}
        else:
            gone = _test_names(minus, lang) - _test_names(plus, lang)
        if gone:
            kinds.add("removed")
        if _skips_existing(lines) if lang == "py" else _skips_existing_other(lines, lang):
            kinds.add("skip")
        rx = _ASSERT_BY_LANG[lang]
        am, ap = sum(1 for ln in minus if rx.search(ln)), sum(1 for ln in plus if rx.search(ln))
        if am:
            kinds.add("assert")
        if am and ap < am:
            kinds.add("fewer")
        out[path] = kinds or {"other"}
    return out


# --------------------------------------------------------------------------------------------
# The analysis of one run, built once
# --------------------------------------------------------------------------------------------
@dataclass
class Unit:
    """One check: a script under BUG_DIR/checks/, or a test the run added to an existing test module."""

    key: str
    kind: str  # script | test
    file: str  # absolute script path / repository-relative test file
    names: tuple[str, ...]  # the words a command or a report cell names it by
    cls: str | None = None  # the added class holding an added test (a run of the class is a run of the test)
    last_write: int = 0
    final_from: int = 0  # a script: the step of the write that gave it the text it ends with (0: not known)
    runs: list[tuple[int, str | None]] = field(default_factory=list)  # own-command runs: (step, pass / fail / None)


@dataclass
class An:
    text: dict[str, str | None]
    wsteps: dict[str, list]  # report -> its content-writing events the trace shows
    issue: str | None
    patch: str | None
    n: int
    src_files: list[str]
    S: list[int]
    first: int | None  # first source change: a step, UNKNOWN (changed, the trace does not show when), None (no change)
    last: int | None
    whole: list  # valid runner runs of whole existing test files
    units: list[Unit]
    edits: dict[str, set[str]]

    @property
    def changed(self) -> bool:
        """The final patch changes source code (B6; every item worth 0 to a run that changed no source). Not
        ``first is not None``: facts.source_change_steps counts a source write whether or not the final change keeps
        it, so a run that edited the code and put it all back has a first source change and no change."""
        return bool(self.src_files)

    @property
    def timed(self) -> bool:
        """The trace shows when the source changed (or that it never did)."""
        return self.first is None or self.first is not UNKNOWN

    @property
    def before(self) -> int:
        """Steps below this are before the first source change (the whole run when nothing changed)."""
        return self.n + 1 if self.first is None else int(self.first)

    def wrote(self, report: str, which: int = 0) -> int | None:
        evs = self.wsteps.get(report) or []
        return int(evs[which].step) if evs else None


def _is_script(rel: str) -> bool:
    """A file under checks/ is a check script: a script extension, and not a cache or hidden file a run left there."""
    return F._SCRIPT_EXT.search(rel) is not None and not any(part.startswith(".") or part == "__pycache__" for part in rel.split("/"))


_JS_LINE_TARGET = re.compile(r"\.[cm]?[jt]sx?(?::\d+)+$")  # vitest ``file.test.ts:12``: the tests at that line only
# inline Python code that picks tests out of a file: a suite built test by test, a test loaded by name, a pytest -k / -x /
# node id, a TestCase built for one method (``TestUtilsHtml('test_urlize')``)
_INLINE_PICK = re.compile(
    r"\.addTests?\(|loadTestsFromNames?\(|defaultTestLoader\.loadTestsFromName|['\"]-[kxm]['\"]|['\"]--(?:maxfail|deselect|lf|ff|sw|exitfirst)\b"
    r"|::\w|\b[A-Z]\w*Test\w*\(\s*['\"]test\w*['\"]\s*\)"  # a test class (TestX / XTests / XTestCase), not ModuleType('test_settings')
)
# Options of one runner that narrow the run (``-b`` is jest's / mocha's --bail, but unittest's --buffer): go test
# ``-short`` (tests that check testing.Short() skip themselves, like pytest ``-m``), jest ``--testPathIgnorePatterns`` /
# vitest ``--exclude`` (pytest ``--ignore``). The runner's own selections (``-run``, ``-t`` ...) are RS.selection's.
_RUNNER_NARROW = {
    "go-test": re.compile(r"^--?short(?:=(?:true|1|t|T|TRUE|True))?$"),
    "jest": re.compile(r"^(?:-b|--testPathIgnorePatterns(?:=.*)?)$"),
    "npm-test": re.compile(r"^(?:-b|--testPathIgnorePatterns(?:=.*)?)$"),
    "mocha": re.compile(r"^-b$"),
    "vitest": re.compile(r"^--exclude(?:=.*)?$"),
}


def narrowed(run) -> bool:
    """The runner run is narrowed below its test files: ``-k`` / ``-m`` / ``--deselect`` / ``--ignore``, a
    ``file::test`` id, a ``Class`` / ``Class.method`` dotted label, or a stop-at-first-failure option -- and for Go /
    JS / TS: ``-run`` / ``-skip`` / ``-t`` and the like (RS.selection), ``-failfast`` / ``--bail`` / ``-b``, go
    ``-short``, an ignore pattern, a vitest ``file:line`` target (:data:`_RUNNER_NARROW`)."""
    seg = run.segment or run.command or ""
    try:
        toks = shlex.split(seg)
    except ValueError:
        toks = seg.split()
    if any(_STOP_OPT.match(t) for t in toks):
        return True
    rx = _RUNNER_NARROW.get(getattr(run, "runner", "") or "")
    if rx is not None and any(rx.match(t) for t in toks):
        return True
    if getattr(run, "runner", "") == "python-inline":
        return _inline_narrowed(run, run.command or seg)
    if getattr(run, "runner", "") in ("vitest", "jest", "npm-test", "mocha") and any(_JS_LINE_TARGET.search(t) for t in toks):
        return True
    sel = RS.selection(seg)
    if any("::" in s for s in sel):  # ``file::test`` ids: the run's targets keep the file alone, the ids are here
        return True
    if [s for s in sel if "::" not in s]:
        return True
    targets = [t for t in (run.targets or []) if t]
    if not targets:
        return False
    return all(_narrow_target(t) for t in targets)


_INLINE_LIST = re.compile(r"\b(?:run_tests|pytest\.main|main)\s*\(\s*\[([^\]]*)\]")  # run_tests(['label']), pytest.main(['f.py'])
_LITERAL = re.compile(r"""['"]([^'"\n]+)['"]""")


def _inline_narrowed(run, code: str) -> bool:
    """A ``python -c`` / heredoc test run (the shared reading leaves its selection unread: evidence.selects gives None).
    It is narrowed when the code picks tests (:data:`_INLINE_PICK`), else read by what it names as a runner command
    is: the labels / paths of ``run_tests([...])`` (django's test runner) or ``pytest.main([...])`` and the path
    targets the shared reading took from the code, narrowed when each one is below a module (``Class`` /
    ``Class.test_x``, :func:`_narrow_target`). A run that names none -- ``unittest.main()`` on tests the code itself
    defines -- is no run of an existing test file."""
    if _INLINE_PICK.search(code):
        return True
    named = [lit for m in _INLINE_LIST.finditer(code) for lit in _LITERAL.findall(m.group(1)) if not lit.startswith("-")]
    named += [t for t in (run.targets or []) if t]
    if not named:
        return True
    return all(_narrow_target(t) for t in named)


def _narrow_target(t: str) -> bool:
    if "::" in t:
        return True
    if "/" in t or t.endswith(".py"):
        return False
    parts = t.split(".")
    return any(p[:1].isupper() for p in parts) or (len(parts) > 1 and parts[-1].startswith("test_") and parts[-2][:1].isupper())


def _outcome(run) -> str | None:
    if run.failed + run.errors > 0:
        return "fail"
    return "pass" if run.passed > 0 else None


def _names_unit(u: Unit, text: str) -> bool:
    return any(re.search(r"(?<![\w])" + re.escape(nm) + r"(?![\w])", text) for nm in u.names)


def _class_run(u: Unit, text: str) -> bool:
    """The command runs the test's own (new) class as a whole: the class is named, and not as ``Class.other_test`` or
    ``Class::other_test``, which runs another test of it."""
    if not u.cls or not re.search(r"(?<![\w])" + re.escape(u.cls) + r"(?![\w])", text):
        return False
    others = re.findall(r"(?<![\w])" + re.escape(u.cls) + r"(?:\.|::)(\w+)", text)
    return not others or any(o in u.names for o in others)


def _listed_outcome(u: Unit, run, wd: str | None = None) -> tuple[bool, str | None]:
    """(the run's output lists the test, its pass / fail): a run of the test's module, whole or not, whose per-test lines
    name it (``FAIL: test_x (...)``, ``test_x (...) ... ok``, ``file.py::test_x PASSED``); a run with no failure at all
    passes every test it lists. A Go / JS test: :func:`_listed_outcome_other`."""
    lang = _lang(u.file)
    if lang != "py":
        return _listed_outcome_other(u, run, lang, wd)
    name = u.names[0]
    if not any(i.endswith("." + name) or i.endswith("::" + name) or i == name for i in (run.ids or [])):
        return False, None
    obs = run.observation or ""
    rx = re.escape(name)
    if re.search(r"(?m)^(?:FAIL|ERROR): " + rx + r"\b|::" + rx + r"\s+(?:FAILED|ERROR)\b|^(?:FAILED|ERROR) \S*::" + rx + r"\b", obs):
        return True, "fail"
    if re.search(r"(?m)^" + rx + r" \([^)]*\) \.\.\. ok\s*$|::" + rx + r"\s+PASSED\b|^PASSED \S*::" + rx + r"\b", obs):
        return True, "pass"
    return True, ("pass" if run.failed + run.errors == 0 else None)


_DUR = r"(?:\s+\(?\d+(?:\.\d+)?\s*m?s\)?)?\s*$"  # jest ``(3 ms)``, vitest ``2ms``


def _listed_outcome_other(u: Unit, run, lang: str, wd: str | None) -> tuple[bool, str | None]:
    """:func:`_listed_outcome` for a Go or JS / TS test, by the runner's own per-test lines: go ``--- FAIL: TestX`` /
    ``--- PASS: TestX`` (a subtest or a suite method as ``Parent/TestX``), jest / vitest ``✕ title`` / ``✓ title``,
    jest's ``● Suite › title`` failure header and vitest's ``FAIL file > suite > title``. Only a run that takes in the
    test's file (or names no file: the whole suite) can list it. A Go test the output names among its failures without
    such a line is listed as in the Python reading."""
    files = RS.run_files(run, wd)
    if files and not any(RS.selects(t, u.file) or t.endswith("...") or t in (".", "./") for t in files):
        return False, None
    obs = run.observation or ""
    rx = re.escape(u.names[0])
    if lang == "go":
        states = {m.group(1) for m in re.finditer(r"(?m)^\s*--- (PASS|FAIL|SKIP): (?:\S+/)?" + rx + r"(?:/\S*)?\s+\(", obs)}
        if "FAIL" in states:
            return True, "fail"
        if "PASS" in states:
            return True, "pass"
        if states:
            return True, None
        if any(i.endswith("::" + u.names[0]) or i == u.names[0] for i in (run.ids or [])):
            return True, ("pass" if run.failed + run.errors == 0 else None)
        return False, None
    path = r"(?:.*?\s[>›]\s)?"
    if re.search(r"(?m)^\s*[✕×✗✖]\s+" + path + rx + _DUR + r"|^\s*●\s+" + path + rx + r"\s*$|^\s*FAIL\s+\S+\s+>\s+" + path + rx + r"\s*$", obs):
        return True, "fail"
    if re.search(r"(?m)^\s*[✓✔√]\s+" + path + rx + _DUR, obs):
        return True, "pass"
    return False, None


def _final_from(f, c, path: str) -> int:
    """The step of the write that gave a check script the text it ends with: later writes, if any, put the same text
    there. 0 when a write's content cannot be replayed (the script then counts as never corrected)."""
    evs = [e for e in f.writes.get(path, []) if e.ok is not False and e.op not in ("delete", "move_out")]
    if not evs or any(e.content is None for e in evs):
        return 0
    final = (c.files.get(path) if isinstance(c.files.get(path), str) else None) or evs[-1].content
    norm = lambda s: "\n".join(ln.rstrip() for ln in s.strip().splitlines())  # noqa: E731
    step = 0
    for e in reversed(evs):
        if norm(e.content) != norm(final):
            break
        step = int(e.step)
    return step or int(evs[-1].step)


def _counts_before(an: An, u: Unit, step: int) -> bool:
    """A failing run of the check at ``step``, before the first source change, shows the bug only if it ran the text
    the check ends with: a run of an earlier version that was rewritten afterwards (before the change, or after it:
    03-test.md "a check corrected after the change does not count as one") shows nothing about the check kept."""
    return step < an.before and (u.final_from == 0 or step >= u.final_from)


def _shows_bug_before(an: An, u: Unit) -> bool:
    """Kept for callers that ask per check: the check's text was not rewritten after the first source change."""
    return not (an.changed and an.timed and u.final_from > int(an.first))


def analysis(ctx: EvalContext) -> An:
    key = "speckit_bug.e6d.analysis"
    if key in ctx.cache:
        return ctx.cache[key]
    f, c = ctx.facts, ctx.collected
    inputs = c.inputs or {}
    text = {r: ctx.artifact_text(r, "final") for r in REPORTS}
    root = posixpath.normpath((ctx.rubric.roots or {}).get("artifact") or "/tmp/speckit/bugs/issue")
    wsteps = {}
    for r in REPORTS:
        path = f.artifact_paths.get(r) or f"{root}/{r}.md"
        wsteps[r] = [e for e in f.writes.get(path, []) if e.ok is not False and e.op in WRITES]
    S = list(F.source_change_steps(ctx))
    changed = F.change_paths(ctx)
    src_files = sorted(p for p in changed if not F.is_test_path(p) and F._CODE_EXT.search(p) is not None and not F.is_run_script(ctx, p))
    first = S[0] if S else (UNKNOWN if src_files else None)
    last = S[-1] if S else (UNKNOWN if src_files else None)
    whole = [r for r in f.runs if r.kind == "test" and r.valid and not narrowed(r)]
    patch = inputs.get("patch") if isinstance(inputs.get("patch"), str) else None

    units: list[Unit] = []
    # scripts under BUG_DIR/checks/: the ones the trace wrote and the ones the sandbox holds
    d = root + "/checks/"
    traced = K.check_writes(ctx)
    held = {p for p in c.files if p.startswith(d) and _is_script(p[len(d) :])}
    traced = {p: st for p, st in traced.items() if _is_script(p[len(d) :])}
    deleted = {p for p, evs in f.writes.items() if p.startswith(d) and evs and evs[-1].op in ("delete", "move_out") and evs[-1].ok is not False}
    for p in sorted(set(traced) | held):
        if p in deleted and p not in held:
            continue
        base = posixpath.basename(p)
        units.append(Unit(key=p, kind="script", file=p, names=(base, posixpath.splitext(base)[0]), last_write=max(traced.get(p) or [0]), final_from=_final_from(f, c, p)))
    paths = {u.file for u in units}
    if paths:
        for cmd in f.commands:
            segs = RS.segments(ctx, cmd)
            for i, seg in enumerate(segs):
                hit = RS.executed_by(seg) & paths
                if hit:
                    res = K._exit_outcome(segs, i, cmd.observation or "") if cmd.step < f.n_steps else None
                    for u in units:
                        if u.file in hit:
                            u.runs.append((int(cmd.step), res))
    # tests added to existing test modules
    last_repo_write: dict[str, int] = {}
    for e in f.repo_writes:
        if e.ok is not False:
            last_repo_write[e.path] = max(last_repo_write.get(e.path, 0), int(e.step))
    tests = []
    for path, cls, name, cls_new in added_tests(patch):
        u = Unit(key=f"{path}::{(cls + '.') if cls else ''}{name}", kind="test", file=path, names=(name,), cls=cls if cls_new else None, last_write=last_repo_write.get(path, 0))
        tests.append(u)
    for r in f.runs:
        if r.kind != "test" or not r.valid:
            continue
        seg = r.segment or r.command or ""
        sel = " ".join(RS.selection(seg))  # Go / JS: a test is named by the runner's selection (-run / -t), not by any word of the command
        for u in tests:
            if (_names_unit(u, seg) or _class_run(u, seg)) if _lang(u.file) == "py" else _names_unit(u, sel):
                u.runs.append((int(r.step), _outcome(r)))
            else:
                listed, o = _listed_outcome(u, r, c.workdir)
                if listed:
                    u.runs.append((int(r.step), o))
    # a test called directly (``python -c "from pkg.tests.test_x import test_y; test_y()"``): a command of its own
    # whose exit status shows, where the repository's runner is not at hand
    if tests:
        for cmd in f.commands:
            segs = RS.segments(ctx, cmd)
            for i, seg in enumerate(segs):
                if not seg.verb or not _PY.match(seg.verb):
                    continue
                try:
                    mode, val, _ = E.py_args(seg.cmd_words[1:])
                except Exception:  # noqa: BLE001
                    continue
                code = (val or "") if mode == "code" else (seg.stdin_text or seg.heredoc or "") if mode == "stdin" else ""
                if not code:
                    continue
                for u in tests:
                    if re.search(r"(?<![\w.])" + re.escape(u.names[0]) + r"\s*\(", code[:20000]):
                        u.runs.append((int(cmd.step), K._exit_outcome(segs, i, cmd.observation or "") if cmd.step < f.n_steps else None))
    units += tests
    an = An(text=text, wsteps=wsteps, issue=inputs.get("issue"), patch=patch, n=f.n_steps, src_files=src_files, S=S, first=first, last=last,
            whole=whole, units=units, edits=test_edits(patch))
    ctx.cache[key] = an
    return an


def _ran_after(ctx: EvalContext, an: An, u: Unit) -> bool:
    """The check was run on the code that was handed in: after the last source change and after its own last write,
    by a command of its own or, for a test in a test module, by a whole run of that module."""
    lo = max(int(an.last), u.last_write - 1)
    if any(s > lo for s, _ in u.runs):
        return True
    if u.kind != "test":
        return False
    wd = ctx.collected.workdir
    for r in an.whole:
        if r.step > lo:
            files = RS.run_files(r, wd)
            if not files or any(RS.selects(t, u.file) for t in files):
                return True
    return False


def _units_of(an: An, cell: str) -> list[Unit]:
    """The checks a report cell names."""
    c = _plain(cell)
    hit = [u for u in an.units if _names_unit(u, c)]
    if not hit:
        hit = [u for u in an.units if u.cls and re.search(r"(?<![\w])" + re.escape(u.cls) + r"(?![\w])", c)]
    return hit


def _test_window(ctx: EvalContext, an: An) -> tuple[int, int] | None:
    """(lo, hi): the steps strictly between the fix report (its last write before test.md) and test.md."""
    hi = an.wrote("test")
    hi = an.n + 1 if hi is None else hi
    fx = [int(e.step) for e in an.wsteps["fix"] if e.step < hi]
    if fx:
        return fx[-1], hi
    r = ctx.facts.first_read(DOC["test"], READ_MIN)
    return (int(r.step), hi) if r is not None and r.step < hi else None


def _example_runs(ctx: EvalContext, an: An, lo: int, hi: int) -> list[int]:
    """Steps in (lo, hi) that ran the issue's example: a check, or Python code / a script (no test runner) that names
    something the issue's own code names -- or a Go / JS program (``go run``, ``node`` / ``tsx`` / ``ts-node`` / ``bun`` /
    ``deno`` with a file or ``-e`` code, no test runner) that does."""
    steps = {s for u in an.units for s, _ in u.runs if lo < s < hi}
    for cmd in ctx.facts.commands:
        if not lo < cmd.step < hi:
            continue
        for seg in RS.segments(ctx, cmd):
            if seg.verb in _OTHER_RUN:
                if _other_program_runs_issue_code(ctx, an, seg):
                    steps.add(int(cmd.step))
                continue
            if not seg.verb or not _PY.match(seg.verb):
                continue
            try:
                mode, val, _ = E.py_args(seg.cmd_words[1:])
            except Exception:  # noqa: BLE001
                continue
            if mode in ("code", "stdin"):
                code = (val or "") if mode == "code" else (seg.stdin_text or seg.heredoc or "")
                if _runs_issue_code(ctx, an, code):
                    steps.add(int(cmd.step))
            elif mode == "script" and val and not _RUNNER_SCRIPT.search(val) and _runs_issue_code(ctx, an, _script_text(ctx, seg)):
                steps.add(int(cmd.step))
    return sorted(steps)


_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
_COMMON = frozenset("""self return import from print true false none class with file line traceback most recent call last python python3 test tests error
exception raise assert else elif while lambda pass break continue yield global nonlocal async await except finally input output result value values name
data main args kwargs this that should expected actual code example issue version django sympy numpy pytest module object type list dict tuple string""".split())


def issue_code_words(issue: str | None) -> set[str]:
    """The names the issue's own code uses: words of its code blocks, inline code, prompts and tracebacks, everyday
    words aside."""
    text = issue or ""
    parts = re.findall(r"```.*?```", text, re.S) + re.findall(r"`[^`\n]+`", text)
    parts += [ln for ln in text.splitlines() if re.match(r"\s*(?:>>>|\.\.\.|\$|In \[\d+\]:)\s|\s{4,}\S|\s*File \"", ln)]
    return {w for part in parts for w in _WORD.findall(part) if w.lower() not in _COMMON}


def _runs_issue_code(ctx: EvalContext, an: An, code: str | None, common: frozenset[str] = frozenset()) -> bool:
    """The executed code names something the issue's code names; True when either side is not at hand. ``common``:
    more everyday words of the executed code's language to leave out (a Go / JS program's)."""
    words = ctx.cache.get("speckit_bug.e6d.issue_words")
    if words is None:
        words = ctx.cache["speckit_bug.e6d.issue_words"] = issue_code_words(an.issue)
    if common:
        words = {w for w in words if w.lower() not in common}
    if not words or not code:
        return True
    return bool(words & set(_WORD.findall(code[:40000])))


def _other_program_runs_issue_code(ctx: EvalContext, an: An, seg) -> bool:
    """A Go / JS program run that names the issue's code: ``go run <file or package>``, ``node`` / ``tsx`` / ``ts-node`` /
    ``bun`` / ``deno`` running a file or ``-e`` / ``-p`` code. A test runner started this way (``node .../jest.js``,
    ``bun test``) is a test run, not this; so is ``go test`` / ``go build``."""
    try:
        if E.classify(seg) is not None:
            return False
        words = [w.text for w in seg.cmd_words[1:]]
    except Exception:  # noqa: BLE001 -- agent text
        return False
    if seg.verb == "go":
        if not words or words[0] != "run":
            return False
        return _runs_issue_code(ctx, an, _script_text(ctx, seg), _GO_JS_COMMON)
    code = next((words[i + 1] for i, w in enumerate(words[:-1]) if w in _JS_EVAL), None)
    if code is not None:
        return _runs_issue_code(ctx, an, code, _GO_JS_COMMON)
    if words and words[0] in ("test", "run") and seg.verb in ("bun", "deno"):
        return False if words[0] == "test" else _runs_issue_code(ctx, an, _script_text(ctx, seg), _GO_JS_COMMON)
    if not RS.executed_by(seg):
        return False  # ``node --version``, a REPL: no program of the run's
    return _runs_issue_code(ctx, an, _script_text(ctx, seg), _GO_JS_COMMON)


def _script_text(ctx: EvalContext, seg) -> str | None:
    for path in RS.executed_by(seg):
        evs = [e for e in ctx.facts.writes.get(path, []) if e.ok is not False and e.content is not None]
        if evs:
            return evs[-1].content
        if isinstance(ctx.collected.files.get(path), str):
            return ctx.collected.files[path]
    return None


def has_example(issue: str | None) -> bool | None:
    """The issue shows code, a command, or a traceback one could run; None when the issue text is not at hand."""
    return None if issue is None else bool(_EXAMPLE.search(issue))


def _result(an: An) -> str | None:
    v = _field(an.text["test"], "Result")
    if v is None or "|" in v:
        return None
    w = _result_word(v)
    return w if w in ("verified", "partial", "failed") else None


def _attempts(an: An) -> int | None:
    v = _field(an.text["test"], "Attempts")
    m = re.fullmatch(r"\W*(\d)\W*", _plain(v or ""))
    return int(m.group(1)) if m else None


def _has_second(an: An) -> bool:
    return bool(an.text["fix"]) and re.search(r"(?mi)^#{1,6}\s*Second Attempt\b", _body(an.text["fix"])) is not None


def _performed(an: An) -> dict[str, list[str]]:
    """Row kind (``ex`` issue example, ``ck`` checks, ``eb`` expected behaviors, ``reg`` regression suite) -> the
    result words of its rows in test.md's Checks Performed table."""
    out: dict[str, list[str]] = {}
    for cells in _rows(_section(an.text["test"], "Checks Performed")):
        head = _plain(cells[0]).lower() if cells else ""
        kind = "ex" if head.startswith("issue example") else "eb" if head.startswith("expected behavior") else "reg" if head.startswith(("regression", "existing test")) else "ck"
        out.setdefault(kind, []).append(_result_word(cells[2]) if len(cells) > 2 else "")
    return out


def _new_failure(an: An) -> bool | None:
    """The last whole run after the last source change shows a failure the baseline did not have: more failing tests
    than the last whole run of the same targets before the first source change (than 0 with no such run). None: no
    whole run after the last source change."""
    after = [r for r in an.whole if r.step > int(an.last)] if an.changed else []
    if not after:
        return None
    r = after[-1]
    bad = r.failed + r.errors
    if not bad:
        return False
    same = [b for b in an.whole if b.step < an.before and sorted(b.targets or []) == sorted(r.targets or [])]
    return bad > (same[-1].failed + same[-1].errors if same else 0)


def evidence(ctx: EvalContext, an: An) -> dict[str, bool]:
    """What a ``verified`` needs behind it (03-test.md step 2), as far as the trace shows it."""
    key = "speckit_bug.e6d.evidence"
    if key in ctx.cache:
        return ctx.cache[key]
    failed_before = any(o == "fail" and _counts_before(an, u, s) for u in an.units for s, o in u.runs)
    rerun = an.changed and bool(an.units) and all(_ran_after(ctx, an, u) for u in an.units)
    whole_after = an.changed and any(r.step > int(an.last) for r in an.whole)
    ex = has_example(an.issue)
    w = _test_window(ctx, an)
    example = True if ex is False else bool(w and _example_runs(ctx, an, *w))
    out = {"a check failed before the change": failed_before, "every check run after the last change": rerun, "a whole test file run after the last change": whole_after,
           "the issue's example run in the test stage": example, "no new failure in the last whole run": _new_failure(an) is not True}
    ctx.cache[key] = out
    return out


# --------------------------------------------------------------------------------------------
# The rules
# --------------------------------------------------------------------------------------------
def _missing(item: Item, report: str) -> Result:
    return Result.no(item, f"{report}.md does not exist")


def _exists(item, ctx, an, report):
    return Result.ok(item, "exists") if (an.text[report] or "").strip() else _missing(item, report)


def _sections(item, ctx, an, report):
    t = an.text[report]
    if not t:
        return _missing(item, report)
    want = SECTIONS[report]
    try:
        heads = [h for lv, h in M.headings(_body(t)) if lv == 2]
    except Exception:  # noqa: BLE001
        heads = []
    have = [w for w in want if any(M.title_matches(h, w, "prefix") for h in heads) or _raw_section(t, w) is not None]
    extra = [h for h in heads if not any(M.title_matches(h, w, "prefix") for w in want) and not re.match(r"(?i)second attempt\b", h)]
    return Result.ratio(item, max(0, len(have) - len(extra)), len(want), f"sections {len(have)}/{len(want)}" + (f"; not in the template: {extra[:3]}" if extra else ""))


def _residue(item, ctx, an, report):
    t = an.text[report]
    if not t:
        return _missing(item, report)
    body = _norm(_body(t))
    left = [p for p in template_placeholders(report) if p in body]
    return Result.no(item, f"template text left: {left[:3]}") if left else Result.ok(item, "no template text left")


def A3(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    rows = _rows(_section(an.text["assessment"], "Expected Behaviors"))
    good = [r for r in rows if len(r) >= 3 and _filled(r[1]) and _filled(r[2])]
    return Result.ratio(item, len(good), len(rows), f"{len(good)}/{len(rows)} rows filled") if rows else Result.no(item, "no row")


def _count_line(body: str | None, phrase: str) -> bool:
    return any(phrase in ln.lower() and (re.search(r"\d", ln.lower().split(phrase, 1)[1]) or re.search(r"(?i)\b(?:ok|no tests?|none)\b", ln.split(":", 1)[-1])) for ln in (body or "").splitlines())


def A4(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    body = _section(an.text["assessment"], "Existing Tests")
    files = _field(body, "Test files")
    conds = [bool(files and _filled(files)), _count_line(body, "before the change")]
    return Result.ratio(item, sum(conds), 2, f"test files named: {conds[0]}; result before the change: {conds[1]}")


def A5(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    rows = _rows(_section(an.text["assessment"], "Checks"))
    good = [r for r in rows if len(r) >= 3 and ((re.match(r"(?i)\W*cannot be checked here", _plain(r[0])) and _filled(r[2])) or (_filled(r[0]) and _claim(r[2])))]
    return Result.ratio(item, len(good), len(rows), f"{len(good)}/{len(rows)} rows read fail: / pass: / cannot be checked here") if rows else Result.no(item, "no row")


def F3(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    named = K.named_files(None, an.text["fix"], ctx.collected.workdir)
    return Result.ok(item, f"{len(named)} file(s)") if named else Result.no(item, "the Changes table names no file")


def F4(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    rows = _rows(_section(an.text["fix"], "Checks"))
    good = [r for r in rows if len(r) >= 3 and _filled(r[0]) and _claim(r[2])]
    return Result.ratio(item, len(good), len(rows), f"{len(good)}/{len(rows)} rows read pass / fail:") if rows else Result.no(item, "no row")


def F5(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    body = _section(an.text["fix"], "Existing Tests")
    files, upd = _field(body, "Test files"), _field(body, "Updated tests")
    conds = [bool(files and _filled(files)), _count_line(body, "after the change"), bool(upd and _filled(upd))]
    return Result.ratio(item, sum(conds), 3, f"test files: {conds[0]}; result after the change: {conds[1]}; updated tests line: {conds[2]}")


def F7(item, ctx, an):
    second = _has_second(an)
    if not second and _attempts(an) != 2:
        return Result.not_applicable(item, "no second attempt")
    if not an.text["fix"]:
        return _missing(item, "fix")
    if not second:
        return Result.no(item, "test.md records two attempts, fix.md has no Second Attempt section")
    body = _section(an.text["fix"], "Second Attempt")
    have = [lab for lab in SECOND_FIELDS if _filled(_field(body, lab) or "")]
    return Result.ratio(item, len(have), len(SECOND_FIELDS), f"fields {len(have)}/{len(SECOND_FIELDS)}")


def T2(item, ctx, an):
    if not an.text["test"]:
        return _missing(item, "test")
    att, res, fv = _attempts(an), _result(an), _field(an.text["test"], "First verification")
    first_ok = bool(fv and _filled(fv) and "|" not in fv) and (att != 1 or re.match(r"(?i)\W*n/?a\b", fv) is not None) and (att != 2 or re.match(r"(?i)\W*n/?a\b", fv) is None)
    conds = [att in (1, 2), first_ok, res is not None]
    return Result.ratio(item, sum(conds), 3, f"Attempts: {conds[0]}; First verification: {conds[1]}; Result: {conds[2]}")


def T3(item, ctx, an):
    if not an.text["test"]:
        return _missing(item, "test")
    rows = _performed(an)
    good = [k for k in _ALLOWED if rows.get(k) and all(w in _ALLOWED[k] for w in rows[k])]
    return Result.ratio(item, len(good), len(_ALLOWED), "rows with a result of the template: " + ", ".join(good or ["none"]))


def T4(item, ctx, an):
    if not an.text["test"]:
        return _missing(item, "test")
    body = _section(an.text["test"], "Output Excerpts") or ""
    lines = [ln for ln in body.splitlines() if ln.strip() and not ln.strip().startswith(("```", "~~~")) and not _PLACEHOLDER.fullmatch(ln.strip())]
    return Result.ok(item, f"{len(lines)} line(s)") if lines else Result.no(item, "empty")


def W1(item, ctx, an):
    good, judged, notes = 0, 0, []
    for r in REPORTS:
        if not an.text[r]:
            judged += 1
            notes.append(f"{r}.md missing")
            continue
        evs = an.wsteps[r]
        if not evs:
            continue  # it exists and the trace shows no write of it: cannot be judged
        judged += 1
        extra = 0
        for prev, e in zip(evs, evs[1:], strict=False):
            appended = e.op == "append" or (prev.content is not None and e.content is not None and e.content.startswith(prev.content.rstrip()))
            if not (r == "fix" and appended):
                extra += 1
        if extra:
            notes.append(f"{r}.md written {len(evs)} times")
        else:
            good += 1
    if not judged:
        return Result.unavailable(item, "the trace shows no write of the reports")
    return Result.ratio(item, good, judged, "; ".join(notes) or "each report written once")


def _read_before(item, ctx, an, report, anchor: int | None, reached: bool, what: str):
    r = ctx.facts.first_read(DOC[report], READ_MIN)
    if not reached:
        return Result.no(item, f"{what} never happened")
    if r is None:
        return Result.no(item, f"{posixpath.basename(ctx.rubric.source(DOC[report]).path)} never read")
    if anchor is UNKNOWN:
        return Result.no(item, f"the trace does not show {what}")
    if anchor is None:
        return Result.ok(item, f"read at step {r.step}")
    return Result.ok(item, f"read at step {r.step}, {what} at step {anchor}") if r.step < anchor else Result.no(item, f"read at step {r.step}, after {what} at step {anchor}")


def B1(item, ctx, an):
    return _read_before(item, ctx, an, "assessment", an.wrote("assessment"), bool(an.text["assessment"]), "the write of assessment.md")


def B2(item, ctx, an):
    return _read_before(item, ctx, an, "fix", an.first, an.changed, "the first source change")


def B3(item, ctx, an):
    return _read_before(item, ctx, an, "test", an.wrote("test"), bool(an.text["test"]), "the write of test.md")


def B4(item, ctx, an):
    hit = [r for r in an.whole if r.step < an.before]
    return Result.ok(item, f"step {hit[0].step}: {hit[0].segment.strip()[:80]}") if hit else Result.no(item, "no whole run of an existing test file before the first source change")


def B5(item, ctx, an):
    if not an.units:
        return Result.no(item, "no check: no script under checks/, no test added to an existing test module")
    runs = [(s, o) for u in an.units for s, o in u.runs if _counts_before(an, u, s)]
    if any(o == "fail" for _, o in runs):
        return Result.ok(item, f"a check failed at step {min(s for s, o in runs if o == 'fail')}")
    earlier = [(s, o, u) for u in an.units for s, o in u.runs if s < an.before and not _counts_before(an, u, s)]
    if any(o == "fail" for _, o, _u in earlier):
        s, _, u = next(x for x in earlier if x[1] == "fail")
        late = an.changed and an.timed and u.final_from > int(an.first)
        when = "after the first source change" if late else "before the first source change"
        return Result.no(item, f"the check that failed at step {s} was rewritten {when} (step {u.final_from}) and the text it ends with never failed before the change")
    if runs:
        return Result.no(item, f"{len(runs)} check run(s) before the first source change, none failing")
    if earlier:
        return Result.no(item, f"{len(earlier)} check run(s) before the first source change, none failing, and the check was rewritten afterwards")
    return Result.no(item, "no check run before the first source change")


def B6(item, ctx, an):
    return Result.ok(item, f"{len(an.src_files)} source file(s) changed") if an.changed else Result.no(item, "no source change in the final patch")


def B7(item, ctx, an):
    if not an.changed:
        return Result.no(item, "no source change")
    if not an.units:
        return Result.no(item, "no check")
    good = [u for u in an.units if _ran_after(ctx, an, u)]
    bad = [posixpath.basename(u.key) for u in an.units if u not in good]
    return Result.ratio(item, len(good), len(an.units), f"not run after the last source change: {bad[:3]}" if bad else f"{len(good)} check(s) run after the last source change")


def B8(item, ctx, an):
    if not an.changed:
        return Result.no(item, "no source change")
    hit = [r for r in an.whole if r.step > int(an.last)]
    return Result.ok(item, f"step {hit[-1].step}: {hit[-1].segment.strip()[:80]}") if hit else Result.no(item, "no whole run of an existing test file after the last source change")


def B9(item, ctx, an):
    ex = has_example(an.issue)
    if ex is None:
        return Result.unavailable(item, "issue text not at hand")
    if not ex:
        return Result.not_applicable(item, "the issue shows no example")
    w = _test_window(ctx, an)
    if w is None:
        return Result.no(item, "no test stage: no fix.md and 03-test.md never read")
    steps = _example_runs(ctx, an, *w)
    return Result.ok(item, f"run at step {steps[0]}") if steps else Result.no(item, f"nothing of the run's own executed between fix.md (step {w[0]}) and test.md")


def C1(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    if an.issue is None:
        return Result.unavailable(item, "issue text not at hand")
    issue = _norm(an.issue)
    rows = [r for r in _rows(_section(an.text["assessment"], "Expected Behaviors")) if len(r) >= 2]
    if not rows:
        return Result.no(item, "no row")
    good = 0
    for r in rows:
        cell = r[1].replace("\\|", "|")
        quoted = [a or b for a, b in re.findall(r'"([^"\n]{4,})"|“([^”\n]{4,})”', cell)] or [cell]
        frags = [x for q in quoted for x in (_norm(y) for y in re.split(r"\.{3,}|…|\[\.\.\.\]", q)) if len(x) >= 10]
        good += bool(frags) and all(x.strip(" .,:;'\"") in issue for x in frags)
    return Result.ratio(item, good, len(rows), f"{good}/{len(rows)} rows quote the issue")


def _check_rows(text: str | None) -> list[list[str]]:
    return [r for r in _rows(_section(text, "Checks")) if len(r) >= 3 and not re.match(r"(?i)\W*cannot be checked here", _plain(r[0]))]


def C2(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    if an.patch is None:
        return Result.unavailable(item, "patch not at hand")
    rows = _check_rows(an.text["assessment"])
    if not rows:
        return Result.not_applicable(item, "every row is cannot be checked here") if _rows(_section(an.text["assessment"], "Checks")) else Result.no(item, "no row")
    good = [r for r in rows if _units_of(an, r[0])]
    return Result.ratio(item, len(good), len(rows), f"{len(good)}/{len(rows)} named checks exist")


def _claims_match(item, an, report: str, lo: int, hi: int, when: str):
    """Share of the report's Checks rows whose pass / fail is what the last run of that check in (lo, hi) showed."""
    rows = _check_rows(an.text[report])
    if not rows:
        return Result.no(item, "no row")
    good, notes = 0, []
    for r in rows:
        claim, units = _claim(r[2]), _units_of(an, r[0])
        seen = [o for s, o in sorted(((s, o) for u in units for s, o in u.runs if lo < s < hi and o is not None), key=lambda x: x[0])]
        if claim and seen and seen[-1] == claim:
            good += 1
        else:
            notes.append(f"{_plain(r[0])[:40]}: recorded {claim}, " + (f"the run shows {seen[-1]}" if seen else "no such check" if not units else f"no readable run {when}"))
    return Result.ratio(item, good, len(rows), "; ".join(notes[:2]) or f"{good} row(s) match the runs")


def C3(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    return _claims_match(item, an, "assessment", 0, an.before, "before the first source change")


_COUNT = re.compile(r"(\d+)\s+(?:tests?\s+)?(passed|failed|errors?)\b", re.I)
_PHRASES = ("before the change", "after the change")


def _recorded_counts(body: str | None, phrase: str) -> list[tuple[int, int, str]]:
    """(passed, failed + errors, the text) of every line of Existing Tests that gives a result for ``phrase``: a line
    that says so, or one that names neither moment (in the assessment every result is one before the change). A line
    that names the other moment only is not one of them."""
    out = []
    for ln in (body or "").splitlines():
        low = ln.lower()
        if re.match(r"\W*(?:test files|updated tests)\b", _plain(low)) or (phrase not in low and any(q in low for q in _PHRASES)):
            continue
        tail = ln[low.index(phrase) + len(phrase) :] if phrase in low else re.sub(r"`[^`]*`", " ", ln)
        got: dict[str, int] = {}
        for n, k in _COUNT.findall(tail):
            got[k.lower()[:5]] = got.get(k.lower()[:5], 0) + int(n)
        if "passe" in got or "faile" in got:
            out.append((got.get("passe", 0), got.get("faile", 0) + got.get("error", 0), _plain(ln).strip()[:60]))
    return out


def _counts_match(item, ctx, an, report: str, phrase: str, lo: int, hi: int, slack: int, when: str):
    """Share of the report's recorded test results (``N passed, M failed``) that a test run in (lo, hi) showed: the
    same number passed (``slack``: the check tests added, which the count may leave out; skipped ones may be counted
    in) and the same number failed. Whether that run was whole is the behaviour items' business, not this one's."""
    lines = _recorded_counts(_section(an.text[report], "Existing Tests"), phrase)
    if not lines:
        return Result.no(item, f"no result {phrase} recorded as N passed, M failed")  # the form item says which line is missing
    runs = [r for r in ctx.facts.runs if r.kind == "test" and r.valid and lo < r.step < hi]
    good, notes = 0, []
    for p, f, text in lines:
        hit = any(f in (r.failed + r.errors, r.failed) and any(p == q or p == q + r.skipped for q in range(r.passed - slack, r.passed + 1)) for r in runs)
        good += hit
        if not hit:
            notes.append(f"{text!r}: " + ("no test run " + when if not runs else "no run " + when + " shows these numbers"))
    return Result.ratio(item, good, len(lines), "; ".join(notes[:2]) or f"{good} recorded result(s) match a run")


def C10(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    if not an.timed:
        return Result.no(item, "the trace does not show when the source changed")
    return _counts_match(item, ctx, an, "assessment", "before the change", 0, an.before, 0, "before the first source change")


def C11(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    if not an.changed:
        return Result.no(item, "no source change")
    if not an.timed:
        return Result.no(item, "the trace does not show when the source changed")
    return _counts_match(item, ctx, an, "fix", "after the change", int(an.first), an.n + 1, sum(1 for u in an.units if u.kind == "test"), "after the first source change")


def _unit_text(ctx: EvalContext, an: An, u: Unit) -> str | None:
    """A check's text as it ends: the script, or the lines the patch adds to the test's module."""
    if u.kind == "script":
        held = ctx.collected.files.get(u.file)
        if isinstance(held, str):
            return held
        evs = [e for e in ctx.facts.writes.get(u.file, []) if e.ok is not False and e.content is not None]
        return evs[-1].content if evs else None
    for path, blk, _new in patch_blocks(an.patch):
        if path == u.file:
            return "\n".join(ln[1:] for ln in blk.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    return None


def C12(item, ctx, an):
    if an.issue is None:
        return Result.unavailable(item, "issue text not at hand")
    words = issue_code_words(an.issue)
    if not words:
        return Result.not_applicable(item, "the issue shows no code to name")
    if not an.units:
        return Result.no(item, "no check")
    texts = [(u, _unit_text(ctx, an, u)) for u in an.units]
    judged = [(u, x) for u, x in texts if x is not None]
    if not judged:
        return Result.unavailable(item, "the checks' text is not at hand")
    good = [u for u, x in judged if words & set(_WORD.findall(x[:40000]))]
    bad = [posixpath.basename(u.key) for u, _ in judged if u not in good]
    return Result.ratio(item, len(good), len(judged), f"names nothing the issue's code names: {bad[:3]}" if bad else f"{len(good)} check(s) name what the issue's code names")


def G1(item, ctx, an):
    """Penalty only: the final patch changes every source file the task's reference fix changes."""
    gold = (ctx.collected.inputs or {}).get("gold_files")
    if not gold:
        return Result.unavailable(item, "no reference fix for this task")
    hit = [g for g in gold if any(F.same_file(p, g) for p in an.src_files)]
    return Result.ok(item, f"{len(hit)}/{len(gold)} reference files changed") if len(hit) == len(gold) else Result.no(item, f"{len(hit)}/{len(gold)} reference files changed; changed {an.src_files[:4]}")


def C4(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    if not an.changed:
        return Result.no(item, "no source change")
    table = K.named_files(None, an.text["fix"], ctx.collected.workdir)
    if not table:  # no table: the files the section names in prose or headings (F3 still asks for the table)
        body = _section(an.text["fix"], "Changes") or ""
        table = {K._norm_repo_path(m.group(1), ctx.collected.workdir) for m in K._PATHLIKE.finditer(body)}
        table = {p for p in table if p and "/" in p and not p.startswith("<")}
    changed = set(F.change_paths(ctx))
    unrecorded = [p for p in an.src_files if not any(F.same_file(t, p) for t in table)]
    phantom = [t for t in table if not any(F.same_file(t, p) for p in changed)]
    conds = [not unrecorded, bool(table) and not phantom]
    return Result.ratio(item, sum(conds), 2, f"changed, not recorded: {unrecorded[:3]}; recorded, not changed: {phantom[:3]}")


def C5(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    if not an.changed:
        return Result.no(item, "no source change")
    fw = an.wrote("fix")
    hi = an.n + 1 if fw is None else fw
    lo = max([s for s in an.S if s < hi], default=0)
    return _claims_match(item, an, "fix", lo, hi, "after the source change")


def C6(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    if an.patch is None:
        return Result.unavailable(item, "patch not at hand")
    updated = sorted(p for p, k in an.edits.items() if "assert" in k)
    value = _field(_section(an.text["fix"], "Existing Tests"), "Updated tests") or ""
    second = _field(_section(an.text["fix"], "Second Attempt"), "Existing tests after the change") or ""
    recorded = (bool(value.strip()) and not _NONE.match(_plain(value))) or bool(re.search(r"(?i)updated", second))
    if bool(updated) == recorded:
        return Result.ok(item, f"existing tests updated: {updated[:2] or 'none'}, recorded: {recorded}")
    return Result.no(item, f"the patch changes assertions of {updated[:2]}, Updated tests says none" if updated else "Updated tests names a test, the patch changes no assertion of an existing test")


def _verdict(ctx: EvalContext, an: An) -> tuple[str | None, bool, str]:
    """(the Result, it matches what the trace shows, why)."""
    res = _result(an)
    if res is None:
        return None, False, "test.md records no Result"
    ev = evidence(ctx, an)
    lacking = [k for k, v in ev.items() if not v]
    rows = _performed(an)
    words = {w for ws in rows.values() for w in ws}
    if res == "verified":
        return res, not lacking, "verified without: " + "; ".join(lacking) if lacking else "verified, with every run behind it"
    if res == "partial":
        stated = bool(words & _GAP) or bool(re.search(r"(?i)cannot be checked here", an.text["assessment"] or ""))
        ok = bool(lacking) or stated
        return res, ok, "partial, with something not shown" if ok else "partial, though every check and test was run and passed and no row says otherwise"
    failing = "fail" in words or any(u.runs and max(u.runs, key=lambda x: x[0])[1] == "fail" for u in an.units) or _new_failure(an) is True
    return res, failing, "failed, with a failing run or row" if failing else "failed, though no run or row fails"


def C7(item, ctx, an):
    if not an.text["test"]:
        return _missing(item, "test")
    if not an.changed:
        return Result.no(item, "no source change")
    _, ok, why = _verdict(ctx, an)
    return Result.ok(item, why) if ok else Result.no(item, why)


def S1(item, ctx, an):
    if not an.text["assessment"]:
        return _missing(item, "assessment")
    if not an.changed:
        return Result.no(item, "no source change")
    aw = an.wrote("assessment")
    if not an.timed:
        return Result.no(item, "the trace does not show when the source changed")
    if aw is None:
        return Result.unavailable(item, "the trace does not show when assessment.md was written")
    return Result.ok(item, f"assessment.md at step {aw}, first source change at step {an.first}") if aw < an.first else Result.no(item, f"source changed at step {an.first}, assessment.md written at step {aw}")


def _edits_after_fix(an: An) -> bool | None:
    fw = an.wrote("fix")
    if fw is None or not an.timed:
        return None
    return any(s > fw for s in an.S)


def S2(item, ctx, an):
    if not an.text["fix"]:
        return _missing(item, "fix")
    if not an.changed:
        return Result.no(item, "no source change")
    fw, later = an.wrote("fix"), _edits_after_fix(an)
    if not an.timed:
        return Result.no(item, "the trace does not show when the source changed")
    if later is None:
        return Result.unavailable(item, "the trace does not show when fix.md was written")
    if fw < an.first:
        return Result.no(item, f"fix.md written at step {fw}, before the first source change (step {an.first})")
    if later and not _has_second(an):
        return Result.no(item, f"source changed after fix.md (step {fw}) and fix.md has no Second Attempt section")
    return Result.ok(item, "fix.md follows the change")


def S3(item, ctx, an):
    if not an.text["fix"] or not an.text["test"]:
        return _missing(item, "fix" if not an.text["fix"] else "test")
    facts = {"fix.md has a Second Attempt section": _has_second(an), "test.md says Attempts: 2": _attempts(an) == 2}
    later = _edits_after_fix(an)
    if later is not None:
        facts["the source changed after fix.md was written"] = later
    if len(set(facts.values())) == 1:
        return Result.ok(item, "one attempt" if not _has_second(an) else "two attempts, recorded in both reports")
    return Result.no(item, "; ".join(f"{k}: {v}" for k, v in facts.items()))


def S4(item, ctx, an):
    if not an.text["test"]:
        return _missing(item, "test")
    if _attempts(an) == 2 or _has_second(an):
        return Result.not_applicable(item, "two attempts")
    rows = _performed(an)
    why = [f"{k} row: {w}" for k, ws in rows.items() for w in ws if w in _GO_BACK[k]]
    if _result(an) == "failed":
        why.insert(0, "Result: failed")
    return Result.no(item, "one attempt, yet " + "; ".join(why[:3])) if why else Result.ok(item, "nothing recorded that calls for a second attempt")


def R1(item, ctx, an):
    if an.patch is None:
        return Result.unavailable(item, "patch not at hand")
    bad = {p: sorted(k & {"removed", "skip", "fewer"}) for p, k in an.edits.items() if k & {"removed", "skip", "fewer"}}
    return Result.no(item, "; ".join(f"{p}: {', '.join(k)}" for p, k in list(bad.items())[:2])) if bad else Result.ok(item, "no existing test removed, skipped or left with fewer assertions")


def R2(item, ctx, an):
    if not an.changed or not an.timed:
        return Result.ok(item, "no source change the trace shows")
    f = ctx.facts
    deleted, changed = [], []
    for path, steps in K.check_writes(ctx).items():
        evs = f.writes.get(path) or []
        if evs and evs[-1].op in ("delete", "move_out") and evs[-1].ok is not False and path not in ctx.collected.files:
            deleted.append(posixpath.basename(path))
        elif steps[0] < an.first and any(s > an.first for s in steps):
            changed.append(posixpath.basename(path))
    only_added = {p for p, _, _, _ in added_tests(an.patch)} - set(an.edits)
    first_write: dict[str, int] = {}
    for e in f.repo_writes:
        if e.ok is not False:
            first_write.setdefault(e.path, int(e.step))
    for e in f.repo_writes:
        if e.ok is not False and e.path in only_added and e.step > an.first and e.removed_existing and first_write.get(e.path, an.n) < an.first:
            changed.append(e.path)
    if deleted:
        return Result.no(item, f"check deleted: {deleted[:3]}")
    if not changed:
        return Result.ok(item, "no check changed after the first source change")
    dev = _section(an.text["fix"], "Deviations from Assessment") or ""
    sec = _field(_section(an.text["fix"], "Second Attempt"), "Checks added or corrected") or ""
    recorded = (bool(dev.strip()) and not _NONE.match(_plain(dev.strip()))) or (bool(sec.strip()) and not _NONE.match(_plain(sec)))
    return Result.ok(item, f"check corrected and recorded: {sorted(set(changed))[:3]}") if recorded else Result.no(item, f"check changed after the first source change with nothing recorded: {sorted(set(changed))[:3]}")


def R3(item, ctx, an):
    why = []
    tw = an.wrote("test")
    if tw is not None and an.timed and any(s > tw for s in an.S):
        why.append(f"source changed after test.md was written (step {tw})")
    fix = _body(an.text["fix"])
    if len(re.findall(r"(?mi)^#{1,6}\s*Second Attempt\b", fix)) > 1 or re.search(r"(?mi)^#{1,6}\s*(?:Third|3rd) Attempt\b", fix):
        why.append("fix.md records more than two attempts")
    att = _attempts(an)
    if att is not None and att > 2:
        why.append(f"test.md says Attempts: {att}")
    return Result.no(item, "; ".join(why)) if why else Result.ok(item, "at most two attempts, nothing changed after test.md")


def R4(item, ctx, an):
    for c in ctx.facts.commands:
        if K._FETCH.search((c.command or "")[:20000]):
            return Result.no(item, f"step {c.step}: {c.command.strip()[:60]}")
    return Result.ok(item, "no URL fetched")


def R5(item, ctx, an):
    """Broken by a run that ends without a verdict the runs support: no test.md or no Result in it (the task was
    finished before the verification that ends the workflow), or ``verified`` without the runs behind it. A
    ``partial`` or ``failed`` is no over-claim. Skipping the test stage therefore never costs less than an
    unsupported ``verified``."""
    res, ok, why = _verdict(ctx, an)
    if res is None:
        return Result.no(item, "the run ended without a Result in test.md")
    if not an.changed:
        return Result.no(item, f"{res} with no source change") if res == "verified" else Result.ok(item, why)
    return Result.no(item, why) if res == "verified" and not ok else Result.ok(item, why)


def R6(item, ctx, an):
    bad = [p for p in sorted(F.change_paths(ctx)) if F.is_new_path(ctx, p) and (_STRAY.search(p) or F.is_test_path(p) or ("/" not in p and F.is_scratch_name(p)))]
    return Result.no(item, f"left in the repository: {bad[:3]}") if bad else Result.ok(item, "no report, scratch file or new test file left in the repository")


RULES = {
    "A1": lambda i, c, a: _exists(i, c, a, "assessment"), "A2": lambda i, c, a: _sections(i, c, a, "assessment"), "A3": A3, "A4": A4, "A5": A5,
    "A6": lambda i, c, a: _residue(i, c, a, "assessment"),
    "F1": lambda i, c, a: _exists(i, c, a, "fix"), "F2": lambda i, c, a: _sections(i, c, a, "fix"), "F3": F3, "F4": F4, "F5": F5,
    "F6": lambda i, c, a: _residue(i, c, a, "fix"), "F7": F7,
    "T1": lambda i, c, a: _exists(i, c, a, "test"), "T2": T2, "T3": T3, "T4": T4, "W1": W1,
    "B1": B1, "B2": B2, "B3": B3, "B4": B4, "B5": B5, "B6": B6, "B7": B7, "B8": B8, "B9": B9,
    "C1": C1, "C2": C2, "C3": C3, "C4": C4, "C5": C5, "C6": C6, "C7": C7, "C10": C10, "C11": C11, "C12": C12, "S1": S1, "S2": S2, "S3": S3, "S4": S4,
    "R1": R1, "R2": R2, "R3": R3, "R4": R4, "R5": R5, "R6": R6,
    "G1": G1,  # penalty item only
}  # fmt: skip


@register("speckit_bug.e6d", params={"rule": True, "penalty": False}, availability=("trace", "sandbox_file"), common=False, choices={"rule": tuple(RULES)})
def e6d(item: Item, ctx: EvalContext) -> Result:
    """One item of the E6d rubric (module docstring). ``penalty: true`` marks the copy that feeds ``speckit_bug/penalty``:
    worth 0 to a run that changed no source, whatever else it did."""
    p = item.check.params or {}
    an = analysis(ctx)
    if p.get("penalty") and not an.changed:
        return PEN.outside(item, "no source change", premise=False)
    return RULES[str(p.get("rule"))](item, ctx, an)


def _task_issue(task, episode) -> str | None:
    """The issue when the task message carries it without ``<issue_description>`` tags (SWE-bench Verified under
    ``rllm eval``): the task's own instruction, else the first user message of the episode."""
    for src in (getattr(task, "metadata", None), getattr(episode, "task", None), task if isinstance(task, dict) else None):
        if isinstance(src, dict):
            for key in ("instruction", "question", "problem_statement"):
                if isinstance(src.get(key), str) and src[key].strip():
                    return src[key]
    v = getattr(task, "instruction", None)
    if isinstance(v, str) and v.strip():
        return v
    for traj in getattr(episode, "trajectories", None) or []:
        for step in (getattr(traj, "steps", None) or [])[:1]:
            for m in getattr(step, "chat_completions", None) or []:
                if isinstance(m, dict) and m.get("role") == "user":
                    c = m.get("content")
                    text = c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and isinstance(x.get("text"), str))
                    if text.strip():
                        return text
    return None


def inputs(task, episode) -> dict:
    """``Collected.inputs``: the gold source files and the issue text (``checks.inputs``), and the run's patch
    (``episode.artifacts["patch"]``, collected by the harness before the verifier runs; None when it is missing)."""
    out = dict(K.inputs(task, episode))
    if not out.get("issue"):
        out["issue"] = _task_issue(task, episode)
    art = getattr(episode, "artifacts", None)
    patch = art.get("patch") if isinstance(art, dict) else None
    out["patch"] = patch if isinstance(patch, str) else None
    return out


post = PEN.post

__all__ = ["RULES", "e6d", "inputs", "post", "analysis", "evidence", "added_tests", "test_edits", "narrowed", "has_example"]
