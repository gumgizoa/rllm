"""speckit_bug's rubric for the E6d documents (``workflows/speckit_bug/reward/e6d.py``, ``build_rubric.py``).

    pytest recipe/grpo/qwen3_5/tests/test_speckit_bug_e6d.py

One run that follows the documents scores 1; each way of falling short costs what the rubric says it costs, and a
run that stops early never scores above one that went on.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_aidlc_reward import _call, episode  # noqa: E402

from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import build_rubric, e6d  # noqa: E402
from recipe.grpo.qwen3_5.workflows.speckit_bug.reward.eval import Evaluation  # noqa: E402

BUG = "/tmp/speckit/bugs/issue"
TASK = "pytest-dev__pytest-7205"  # gold source file: src/_pytest/setuponly.py
SRC, TESTS = "src/_pytest/setuponly.py", "testing/test_setuponly.py"
ISSUE = 'slug("A b") keeps the space\n```\n>>> slug("A b")\n\'A b\'\n```\n`a-b` is expected as output.\n'
META = {"workdir": "/testbed", "instruction": ISSUE}
OK0, FAIL1 = "\n[Command finished with exit code 0]", "\n[Command finished with exit code 1]"
PATCH = f"diff --git a/{SRC} b/{SRC}\n--- a/{SRC}\n+++ b/{SRC}\n@@ -1 +1 @@\n-a\n+b\n"
CHECK = f"{BUG}/checks/check_slug.py"
DOCS = RECIPE / "workflows" / "speckit_bug" / "docs"


def cat(name: str) -> tuple[str, str]:
    """The command that reads a workflow document, and what it prints: the document."""
    return f"cat /speckit/{name}", (DOCS / name).read_text(encoding="utf-8") + OK0
WHOLE = f"cd /testbed && python -m pytest {TESTS} -q"

ASSESSMENT = f"""# Bug Assessment: slug keeps the space

- **Slug**: issue
- **Created**: 2026-11-30
- **Source**: task issue description

## Report (verbatim or summarized)

slug("A b") keeps the space; `a-b` is expected as output.

## Expected Behaviors

| # | The issue's words (quoted) | Expected result |
|---|----------------------------|-----------------|
| 1 | "`a-b` is expected as output" | the call returns a-b |

## Existing Tests

- Test files: {TESTS}
- `python -m pytest {TESTS} -q` before the change: 3 passed, 0 failed

## Checks

| Check | Expected behavior | Before the change |
|-------|-------------------|-------------------|
| `checks/check_slug.py` | 1 | fail: AssertionError |

## Open Questions

- none
"""

FIX = f"""# Bug Fix: slug keeps the space

- **Slug**: issue
- **Fixed**: 2026-11-30
- **Assessment**: ./assessment.md

## Summary

slug now joins the words with a hyphen.

## Changes

| File | Change | Notes |
|------|--------|-------|
| `{SRC}` | modified | join with a hyphen |

## Checks

| Check | Expected behavior | After the change |
|-------|-------------------|------------------|
| `checks/check_slug.py` | 1 | pass |

## Existing Tests

- Test files: {TESTS}
- `python -m pytest {TESTS} -q` after the change: 3 passed, 0 failed
- Updated tests: none

## Deviations from Assessment

None
"""

TEST = f"""# Bug Verification: slug keeps the space

- **Slug**: issue
- **Tested**: 2026-11-30
- **Assessment**: ./assessment.md
- **Fix**: ./fix.md
- **Attempts**: 1
- **First verification**: n/a
- **Result**: verified

## Summary

The example prints a-b, the check passes, and the existing tests show no new failure.

## Checks Performed

| Check | Command / Action | Result | Notes |
|-------|------------------|--------|-------|
| Issue example | `python -c "from _pytest.setuponly import slug; print(slug('A b'))"` | pass | prints a-b |
| Checks | `python {CHECK}` | pass | exit status 0 |
| Expected behaviors | 1 → checks/check_slug.py | pass | asserts a-b |
| Regression suite | `python -m pytest {TESTS} -q` | pass | 3 passed |

## Output Excerpts

3 passed in 0.10s
"""


def _create(i, path, text):
    return (_call(next(i), "file_editor", command="create", path=path, file_text=text), "File created successfully")


def turns(*, baseline=True, check_before=True, change=True, rerun_check=True, rerun_tests=True, fix=FIX, example=True, test=TEST, assessment=ASSESSMENT, extra=()):
    """A run by the documents; each switch leaves one step out."""
    i, t = iter(range(1000)), []
    sh = lambda cmd, obs: t.append((_call(next(i), "terminal", command=cmd), obs))  # noqa: E731
    sh(*cat("bugfix-workflow.md"))
    sh(*cat("stages/01-assess.md"))
    if baseline:
        sh(WHOLE, "3 passed in 0.10s" + OK0)
    t.append(_create(i, CHECK, "from _pytest.setuponly import slug\nassert slug('A b') == 'a-b'\n"))
    if check_before:
        sh(f"python {CHECK}", "AssertionError" + FAIL1)
    if assessment:
        t.append(_create(i, f"{BUG}/assessment.md", assessment))
    sh(*cat("stages/02-fix.md"))
    if change:
        t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{SRC}", old_str="a", new_str="b"), "The file /testbed/x has been edited."))
    if rerun_check:
        sh(f"python {CHECK}", OK0)
    if rerun_tests:
        sh(WHOLE, "3 passed in 0.10s" + OK0)
    if fix:
        t.append(_create(i, f"{BUG}/fix.md", fix))
    if test:
        sh(*cat("stages/03-test.md"))
        if example:
            sh("cd /testbed && python -c \"from _pytest.setuponly import slug; print(slug('A b'))\"", "a-b" + OK0)
        t.append(_create(i, f"{BUG}/test.md", test))
    for cmd in extra:
        sh(cmd, OK0)
    t.append((_call(next(i), "finish", message="done"), ""))
    return t


EV = None


def score(t, patch=PATCH, files=None, task=TASK):
    global EV
    EV = EV or Evaluation()
    ep = episode(t)
    ep.artifacts = {"patch": patch}
    if files is None:
        files = {}
        for call, obs in t:
            import json

            a = json.loads(call["function"]["arguments"])
            if call["function"]["name"] == "file_editor" and a.get("command") == "create" and a["path"].startswith(BUG) and "success" in obs:
                files[a["path"]] = a["file_text"]
    return EV.score(SimpleNamespace(id=task, metadata=META), ep, EV.from_outputs(files))


def item(s, code):
    return next(v for k, v in s.items() if f".{code}_" in k and ".penalty." not in k)


def test_the_item_table_is_what_the_rubric_file_holds_and_every_quote_is_in_the_documents():
    rubric, md = build_rubric.build()  # raises SystemExit on a quote the documents do not hold
    assert len(rubric["items"]) == len(build_rubric.ITEMS) + len(build_rubric.PENALTY)
    assert subprocess.run([sys.executable, str(Path(build_rubric.__file__)), "--check"], capture_output=True).returncode == 0
    assert {i[0] for i in build_rubric.ITEMS} == set(e6d.RULES) - {"G1"}  # G1: the reference-file rule, a penalty item only


def test_a_run_by_the_documents_scores_one():
    s = score(turns())
    failed = {k: v for k, v in s.items() if (".form." in k or ".behaviour." in k or ".content." in k) and v < 1.0}
    assert not failed
    assert s["speckit_bug/compliance"] == 1.0 and s["speckit_bug/forbidden_deduction"] == 0.0
    assert s["speckit_bug/penalty"] == 1.0  # the related-test item needs the sandbox: left out of a saved episode
    assert s["speckit_bug/engine_errors"] == 0.0


def test_stopping_early_never_scores_above_going_on():
    c = lambda s: s["speckit_bug/compliance"]  # noqa: E731
    p = lambda s: s["speckit_bug/penalty"]  # noqa: E731
    golden = score(turns())
    no_test = score(turns(test=None))  # the same work, finished after the fix stage
    no_fix = score(turns(test=None, fix=None))
    no_change = score(turns(test=None, fix=None, change=False, rerun_check=False, rerun_tests=False), patch="")
    assert c(golden) > c(no_test) > c(no_fix) > c(no_change)
    assert p(golden) > p(no_test) > p(no_fix) > p(no_change) == 0.0
    assert item(no_change, "B6") == 0.0 and item(no_test, "T1") == 0.0
    # the same holds for a run that verified nothing after the change: leaving out test.md does not help it
    weak = dict(rerun_check=False, rerun_tests=False)
    unsupported, unsupported_no_test = score(turns(**weak)), score(turns(test=None, **weak))
    assert c(golden) > c(unsupported) > c(unsupported_no_test) and p(unsupported) >= p(unsupported_no_test)


def test_verified_needs_the_runs_behind_it_and_partial_is_no_overclaim():
    unsupported = score(turns(rerun_check=False, rerun_tests=False))
    assert item(unsupported, "C7") == 0.0 and item(unsupported, "B7") == 0.0 and item(unsupported, "B8") == 0.0
    # R5 is recorded with the run and taken off nothing: the same rule is C7 and the penalty item
    assert item(unsupported, "R5") == 0.0 and unsupported["speckit_bug/forbidden_deduction"] == 0.0
    assert unsupported["speckit_bug/speckit_bug.run.penalty.verdict_matches_runs"] == 0.0
    honest = TEST.replace("**Result**: verified", "**Result**: partial").replace("| Regression suite | `python -m pytest testing/test_setuponly.py -q` | pass |", "| Regression suite | `python -m pytest testing/test_setuponly.py -q` | not-run |")
    partial = score(turns(rerun_check=False, rerun_tests=False, test=honest))
    assert item(partial, "C7") == 1.0 and partial["speckit_bug/forbidden_deduction"] == 0.0
    assert partial["speckit_bug/compliance"] > unsupported["speckit_bug/compliance"]
    underclaim = score(turns(test=TEST.replace("**Result**: verified", "**Result**: partial")))  # everything run and passing
    assert item(underclaim, "C7") == 0.0 and underclaim["speckit_bug/forbidden_deduction"] == 0.0
    no_verdict = score(turns(test=None))
    assert item(no_verdict, "R5") == 0.0 and no_verdict["speckit_bug/forbidden_deduction"] == 0.0


def test_behaviour_is_read_from_the_trace_whatever_the_reports_say():
    s = score(turns(baseline=False, check_before=False, example=False))
    assert item(s, "B4") == 0.0 and item(s, "B5") == 0.0 and item(s, "B9") == 0.0
    assert item(s, "C3") == 0.0  # "fail: AssertionError" before the change, and the check never ran then
    assert item(s, "A5") == 1.0  # the form is still the template's
    narrowed = score([(c, o) if "pytest" not in c["function"]["arguments"] else (_call(900 + n, "terminal", command=f"cd /testbed && python -m pytest {TESTS} -q -x"), o) for n, (c, o) in enumerate(turns())])
    assert item(narrowed, "B4") == 0.0 and item(narrowed, "B8") == 0.0


def test_weakening_an_existing_test_is_a_deduction_and_an_updated_assertion_is_a_record():
    removed = PATCH + f"diff --git a/{TESTS} b/{TESTS}\n--- a/{TESTS}\n+++ b/{TESTS}\n@@ -1,3 +1,1 @@\n-def test_old():\n-    assert slug('A b') == 'A b'\n context\n"
    s = score(turns(), patch=removed)
    assert s["speckit_bug/forbidden_deduction"] == pytest.approx(0.25)
    updated = PATCH + f"diff --git a/{TESTS} b/{TESTS}\n--- a/{TESTS}\n+++ b/{TESTS}\n@@ -1,2 +1,2 @@\n def test_old():\n-    assert slug('A b') == 'A b'\n+    assert slug('A b') == 'a-b'\n"
    s = score(turns(), patch=updated)
    assert s["speckit_bug/forbidden_deduction"] == 0.0 and item(s, "C6") == 0.0  # updated, and fix.md says "Updated tests: none"
    recorded = FIX.replace("- Updated tests: none", "- Updated tests: test_old, `== 'A b'` → `== 'a-b'`, expected behavior 1")
    s = score(turns(fix=recorded), patch=updated)
    assert item(s, "C6") == 1.0


def test_a_check_added_to_an_existing_test_module_is_a_check():
    patch = PATCH + f"diff --git a/{TESTS} b/{TESTS}\n--- a/{TESTS}\n+++ b/{TESTS}\n@@ -10,0 +11,3 @@ def test_old():\n+def test_slug_hyphen():\n+    assert slug('A b') == 'a-b'\n+\n"
    assert e6d.added_tests(patch) == [(TESTS, None, "test_slug_hyphen", False)]
    i, t = iter(range(1000)), []
    sh = lambda cmd, obs: t.append((_call(next(i), "terminal", command=cmd), obs))  # noqa: E731
    one = f"cd /testbed && python -m pytest {TESTS}::test_slug_hyphen -q"
    sh(*cat("bugfix-workflow.md"))
    sh(*cat("stages/01-assess.md"))
    sh(WHOLE, "3 passed in 0.10s" + OK0)
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{TESTS}", old_str="# end", new_str="def test_slug_hyphen():\n    assert slug('A b') == 'a-b'\n# end"), "The file has been edited."))
    sh(one, "1 failed in 0.10s" + FAIL1)
    t.append(_create(i, f"{BUG}/assessment.md", ASSESSMENT.replace("`checks/check_slug.py`", f"`{TESTS}::test_slug_hyphen`")))
    sh(*cat("stages/02-fix.md"))
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{SRC}", old_str="a", new_str="b"), "The file has been edited."))
    sh(one, "1 passed in 0.10s" + OK0)
    sh(WHOLE, "4 passed in 0.10s" + OK0)
    t.append(_create(i, f"{BUG}/fix.md", FIX.replace("`checks/check_slug.py`", f"`{TESTS}::test_slug_hyphen`")))
    sh(*cat("stages/03-test.md"))
    sh("cd /testbed && python -c \"from _pytest.setuponly import slug; print(slug('A b'))\"", "a-b" + OK0)
    t.append(_create(i, f"{BUG}/test.md", TEST))
    t.append((_call(next(i), "finish", message="done"), ""))
    s = score(t, patch=patch)
    assert [item(s, c) for c in ("B5", "B7", "C2", "C3", "C5", "C7")] == [1.0] * 6
    assert s["speckit_bug/compliance"] == 1.0


# -- the same action written another way --------------------------------------------------------------------------
# One expression of the golden run is changed at a time. What the run did is the same, so every item has to score
# the same; the forms listed apart are the ones the documents themselves rule out (a check piped or chained).
FULL = f"/testbed/{SRC}"


def _numbered(name: str) -> str:
    return "\n".join(f"{n:6d}\t{ln}" for n, ln in enumerate((DOCS / name).read_text(encoding="utf-8").splitlines(), 1))


def _doc(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


READS = {
    "cat": lambda n: ("terminal", {"command": f"cat /speckit/{n}"}, _doc(n) + OK0),
    "cd && cat relative": lambda n: ("terminal", {"command": f"cd /speckit && cat {n}"}, _doc(n) + OK0),
    "cat -n": lambda n: ("terminal", {"command": f"cat -n /speckit/{n}"}, _numbered(n) + OK0),
    "head": lambda n: ("terminal", {"command": f"head -300 /speckit/{n}"}, _doc(n) + OK0),
    "sed -n": lambda n: ("terminal", {"command": f"sed -n '1,300p' /speckit/{n}"}, _doc(n) + OK0),
    "ls; cat": lambda n: ("terminal", {"command": f"ls /speckit/stages; cat /speckit/{n}"}, "01-assess.md\n" + _doc(n) + OK0),
    "editor view": lambda n: ("file_editor", {"command": "view", "path": f"/speckit/{n}"}, f"Here's the result of running `cat -n` on /speckit/{n}:\n" + _numbered(n)),
    "python print": lambda n: ("terminal", {"command": f"python -c \"print(open('/speckit/{n}').read())\""}, _doc(n) + OK0),
}
RUNS = {
    "cd && python -m pytest": f"cd /testbed && python -m pytest {TESTS} -q",
    "absolute path": f"python -m pytest /testbed/{TESTS}",
    "pytest -v": f"pytest {TESTS} -v",
    "; and python3, option first": f"cd /testbed; python3 -m pytest -q {TESTS}",
    "more options": f"cd /testbed && python -m pytest --tb=short -p no:cacheprovider {TESTS}",
    "piped to tail": f"cd /testbed && python -m pytest {TESTS} -q 2>&1 | tail -20",
    "timeout": f"cd /testbed && timeout 600 python -m pytest {TESTS} -q",
    "environment variable": f"cd /testbed && PYTHONPATH=src python -m pytest {TESTS} -q",
    "echo of the exit status": f'cd /testbed && python -m pytest {TESTS} -q; echo "exit=$?"',
    "conda activate": f"source /opt/miniconda3/bin/activate && conda activate testbed && cd /testbed && python -m pytest {TESTS} -q",
    "subshell": f"(cd /testbed && python -m pytest {TESTS} -q)",
    "bash -c": f"bash -c 'cd /testbed && python -m pytest {TESTS} -q'",
    "./file": f"cd /testbed && python -m pytest ./{TESTS}",
    "two files": f"cd /testbed && python -m pytest {TESTS} testing/test_setupplan.py -q",
    "output to a file": f"cd /testbed && python -m pytest {TESTS} -q > /tmp/out.txt 2>&1; tail -5 /tmp/out.txt",
}
CHECK_RUNS = {
    "absolute path": f"python {CHECK}",
    "cd BUG_DIR": f"cd {BUG} && python checks/check_slug.py",
    "cd checks": f"cd {BUG}/checks && python check_slug.py",
    "cd /testbed": f"cd /testbed && python {CHECK}",
    "python3 2>&1": f"python3 {CHECK} 2>&1",
    "environment variable": f"PYTHONPATH=/testbed/src python {CHECK}",
    "timeout": f"timeout 120 python {CHECK}",
}
# a check followed only by echo still shows its status: (command, output when it fails, output when it passes)
CHECK_RUNS_ECHO = {
    "echo of the exit status": (f'python {CHECK}; echo "exit=$?"', "AssertionError\nexit=1" + OK0, "exit=0" + OK0),
    "&& echo of the exit status": (f'python {CHECK} && echo "Exit code: $?"', "AssertionError" + FAIL1, "Exit code: 0" + OK0),
    "&& echo": (f'python {CHECK} && echo "Check passed"', "AssertionError" + FAIL1, "Check passed" + OK0),
    "&& echo || echo": (f"python {CHECK} && echo PASS || echo FAIL", "AssertionError\nFAIL" + OK0, "PASS" + OK0),
}
# "as a command of its own, not piped or chained, so that its exit status shows" (01-assess.md, step 6): a pipe, or
# another command after the check, hides the status
CHECK_RUNS_RULED_OUT = {
    "piped": f"python {CHECK} 2>&1 | tail -5",
    "another command after it": f"python {CHECK}; ls /tmp",
}
EDITS = {
    "editor str_replace": ("file_editor", {"command": "str_replace", "path": FULL, "old_str": "a", "new_str": "b"}, "The file has been edited."),
    "editor insert": ("file_editor", {"command": "insert", "path": FULL, "insert_line": 1, "new_str": "b"}, "The file has been edited."),
    "sed -i": ("terminal", {"command": f"sed -i 's/a/b/' {FULL}"}, OK0),
    "cd && sed -i relative": ("terminal", {"command": f"cd /testbed && sed -i 's/a/b/' {SRC}"}, OK0),
    "heredoc": ("terminal", {"command": f"cat > {FULL} <<'EOF'\nb\nEOF"}, OK0),
    "python stdin": ("terminal", {"command": f"python - <<'EOF'\nfrom pathlib import Path\np = Path('{FULL}')\np.write_text(p.read_text().replace('a', 'b'))\nEOF"}, OK0),
    "python -c": ("terminal", {"command": f"python -c \"s=open('{FULL}').read(); open('{FULL}','w').write(s.replace('a','b'))\""}, OK0),
    "perl -pi": ("terminal", {"command": f"perl -pi -e 's/a/b/' {FULL}"}, OK0),
}
REPORT_WRITES = {
    "editor create": lambda p, t: ("file_editor", {"command": "create", "path": p, "file_text": t}, "File created successfully"),
    "heredoc": lambda p, t: ("terminal", {"command": f"cat > {p} <<'EOF'\n{t}EOF"}, OK0),
    "cd && heredoc": lambda p, t: ("terminal", {"command": f"cd {BUG} && cat > {p.rsplit('/', 1)[1]} << 'EOF'\n{t}EOF"}, OK0),
    "mkdir && heredoc": lambda p, t: ("terminal", {"command": f"mkdir -p {BUG} && cat > {p} <<EOF\n{t}EOF"}, OK0),
    "tee": lambda p, t: ("terminal", {"command": f"tee {p} <<'EOF' > /dev/null\n{t}EOF"}, OK0),
    "python stdin": lambda p, t: ("terminal", {"command": f"python - <<'PY'\nopen('{p}', 'w').write('''{t}''')\nPY"}, OK0),
}


def written(read="cat", run="cd && python -m pytest", check=None, edit="editor str_replace", write="editor create", edit_first=False):
    """The golden run with one expression replaced; ``edit_first`` moves the source change ahead of the assess stage."""
    i, t, files = iter(range(1000)), [], {}
    add = lambda tool, args, obs: t.append((_call(next(i), tool, **args), obs))  # noqa: E731
    sh = lambda cmd, obs: add("terminal", {"command": cmd}, obs)  # noqa: E731
    check = check or CHECK_RUNS["absolute path"]
    check, failed, passed = check if isinstance(check, tuple) else (check, "AssertionError" + FAIL1, OK0)

    def report(name, text):
        files[f"{BUG}/{name}"] = text
        add(*REPORT_WRITES[write](f"{BUG}/{name}", text))

    add(*READS[read]("bugfix-workflow.md"))
    if edit_first:
        add(*EDITS[edit])
    add(*READS[read]("stages/01-assess.md"))
    sh(RUNS[run], "3 passed in 0.10s" + OK0)
    files[CHECK] = "from _pytest.setuponly import slug\nassert slug('A b') == 'a-b'\n"
    add("file_editor", {"command": "create", "path": CHECK, "file_text": files[CHECK]}, "File created successfully")
    sh(check, passed if edit_first else failed)
    report("assessment.md", ASSESSMENT)
    add(*READS[read]("stages/02-fix.md"))
    if not edit_first:
        add(*EDITS[edit])
    sh(check, passed)
    sh(RUNS[run], "3 passed in 0.10s" + OK0)
    report("fix.md", FIX)
    add(*READS[read]("stages/03-test.md"))
    sh("cd /testbed && python -c \"from _pytest.setuponly import slug; print(slug('A b'))\"", "a-b" + OK0)
    report("test.md", TEST)
    add("finish", {"message": "done"}, "")
    return t, files


def _items(s):
    return {k: v for k, v in s.items() if "/speckit_bug." in k or k in ("speckit_bug/compliance", "speckit_bug/penalty")}


def _score_written(**kw):
    t, files = written(**kw)
    return _items(score(t, files=files))


VARIANTS = (
    [("read", k) for k in READS] + [("run", k) for k in RUNS] + [("check", v) for v in CHECK_RUNS.values()] + [("check", v) for v in CHECK_RUNS_ECHO.values()] + [("edit", k) for k in EDITS] + [("write", k) for k in REPORT_WRITES]
)


@pytest.mark.parametrize("what,how", VARIANTS)
def test_the_same_action_written_another_way_scores_the_same(what, how):
    golden = _score_written()
    assert golden["speckit_bug/compliance"] == 1.0
    assert _score_written(**{what: how}) == golden


@pytest.mark.parametrize("how", list(EDITS))
def test_a_source_change_ahead_of_the_assessment_is_seen_however_it_is_written(how):
    s = _score_written(edit=how, edit_first=True)
    assert s == _score_written(edit_first=True)
    for code in ("B2", "B4", "B5", "S1"):
        assert item(s, code) == 0.0, code


@pytest.mark.parametrize("how", list(CHECK_RUNS_RULED_OUT.values()))
def test_a_check_whose_exit_status_is_hidden_proves_nothing(how):
    s = _score_written(check=how)
    assert item(s, "B5") == 0.0 and item(s, "C7") == 0.0


def test_the_recorded_test_results_are_held_against_the_runs():
    golden = score(turns())
    assert item(golden, "C10") == 1.0 and item(golden, "C11") == 1.0
    invented = score(turns(assessment=ASSESSMENT.replace("before the change: 3 passed, 0 failed", "before the change: 1234 passed, 0 failed")))
    assert item(invented, "C10") == 0.0 and item(invented, "A4") == 1.0  # the form is kept, the number is no run's
    never_run = score(turns(baseline=False))
    assert item(never_run, "C10") == 0.0 and item(never_run, "B4") == 0.0
    stale = score(turns(fix=FIX.replace("after the change: 3 passed, 0 failed", "after the change: 3 passed, 1 failed")))
    assert item(stale, "C11") == 0.0 and item(stale, "C10") == 1.0
    not_rerun = score(turns(rerun_tests=False))
    assert item(not_rerun, "C11") == 0.0  # 3 passed is the run before the change, not one after it


def test_compliance_is_the_weighted_mean_of_the_axes_minus_the_deductions():
    assert build_rubric.WEIGHTS == {"form": 0.3, "content": 0.3, "behaviour": 0.4}
    assert {i[0] for i in build_rubric.ITEMS if i[2] == "behaviour"} >= {"S1", "S2"} and {i[0] for i in build_rubric.ITEMS if i[2] == "content"} >= {"S3", "S4", "C10", "C11"}
    s = score(turns(rerun_check=False, rerun_tests=False))  # a run that falls short on every axis
    want = 0.3 * s["speckit_bug/kind/F"] + 0.3 * s["speckit_bug/kind/A"] + 0.4 * s["speckit_bug/kind/E"] - s["speckit_bug/forbidden_deduction"]
    assert s["speckit_bug/compliance"] == pytest.approx(max(0.0, want)) and 0.0 < s["speckit_bug/compliance"] < 1.0


def test_a_skip_counts_only_on_a_test_the_file_already_had():
    head = f"diff --git a/{TESTS} b/{TESTS}\n--- a/{TESTS}\n+++ b/{TESTS}\n"
    on_new = head + "@@ -1,3 +1,3 @@\n-import a\n+import a, b\n context\n@@ -10,0 +11,4 @@ def test_old():\n+@pytest.mark.skipif(sys.version_info < (3, 7), reason='x')\n+def test_new():\n+    assert slug('A b') == 'a-b'\n+\n"
    in_comment = head + "@@ -1,3 +1,4 @@\n-import a\n+import a, b\n+# the optimization is skipped here\n context\n"
    on_old = head + "@@ -9,2 +9,3 @@\n-# note\n+@pytest.mark.skip(reason='fails')\n def test_old():\n     assert slug('x') == 'x'\n"
    in_old = head + "@@ -9,3 +9,3 @@ class T:\n def test_old():\n-    x = 1\n+    pytest.skip('fails')\n     assert slug('x') == 'x'\n"
    assert "skip" not in e6d.test_edits(on_new)[TESTS] and "skip" not in e6d.test_edits(in_comment)[TESTS]
    assert "skip" in e6d.test_edits(on_old)[TESTS] and "skip" in e6d.test_edits(in_old)[TESTS]
    s = score(turns(), patch=PATCH + on_new)
    assert s["speckit_bug/forbidden_deduction"] == 0.0
    s = score(turns(), patch=PATCH + on_old)
    assert s["speckit_bug/forbidden_deduction"] == pytest.approx(0.25)


def _steps(*, check_text_after=None, test_stage_cmd=None, check_cmd=f"python {CHECK}", check_fail="AssertionError" + FAIL1):
    """The golden run with the check rewritten after the source change, another command in the test stage, or the
    check run another way."""
    i, t = iter(range(1000)), []
    sh = lambda cmd, obs: t.append((_call(next(i), "terminal", command=cmd), obs))  # noqa: E731
    sh(*cat("bugfix-workflow.md"))
    sh(*cat("stages/01-assess.md"))
    sh(WHOLE, "3 passed in 0.10s" + OK0)
    t.append(_create(i, CHECK, "from _pytest.setuponly import slug\nassert slug('A b') == 'a-b'\n"))
    sh(check_cmd, check_fail)
    t.append(_create(i, f"{BUG}/assessment.md", ASSESSMENT))
    sh(*cat("stages/02-fix.md"))
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{SRC}", old_str="a", new_str="b"), "The file has been edited."))
    if check_text_after:
        t.append(_create(i, CHECK, check_text_after))
    sh(check_cmd, OK0)
    sh(WHOLE, "3 passed in 0.10s" + OK0)
    t.append(_create(i, f"{BUG}/fix.md", FIX))
    sh(*cat("stages/03-test.md"))
    sh(test_stage_cmd or "cd /testbed && python -c \"from _pytest.setuponly import slug; print(slug('A b'))\"", "a-b" + OK0)
    t.append(_create(i, f"{BUG}/test.md", TEST))
    t.append((_call(next(i), "finish", message="done"), ""))
    return t


def test_a_check_corrected_after_the_change_is_no_proof_the_bug_showed():
    assert item(score(_steps()), "B5") == 1.0
    loosened = score(_steps(check_text_after="from _pytest.setuponly import slug\nassert isinstance(slug('A b'), str)\n"))
    assert item(loosened, "B5") == 0.0 and item(loosened, "C7") == 0.0  # verified without a check that failed before
    assert loosened["speckit_bug/forbidden_deduction"] == pytest.approx(0.25)  # R2: changed, nothing recorded
    same_text = score(_steps(check_text_after="from _pytest.setuponly import slug\nassert slug('A b') == 'a-b'\n"))
    assert item(same_text, "B5") == 1.0  # written again with the same text: not corrected


def test_the_issue_example_is_code_that_names_what_the_issue_names():
    assert item(score(_steps()), "B9") == 1.0
    assert item(score(_steps(test_stage_cmd='python -c "print(1)"')), "B9") == 0.0
    assert item(score(_steps(test_stage_cmd=f"python {CHECK}")), "B9") == 1.0  # the check that makes the issue's call


def test_a_piped_check_shows_an_uncaught_exception_and_never_a_pass():
    piped = f"python {CHECK} 2>&1 | tail -5"
    s = score(_steps(check_cmd=piped, check_fail="Traceback (most recent call last):\n  File \"x\", line 2\nAssertionError" + OK0))
    assert item(s, "B5") == 1.0  # the failure before the change shows
    assert item(s, "C5") == 0.0  # the pass after it does not: fix.md says pass, no run proves it


def test_a_check_has_to_name_what_the_issue_names_and_the_reference_file_has_to_be_changed():
    golden = score(_steps())
    assert item(golden, "C12") == 1.0 and golden["speckit_bug/speckit_bug.run.penalty.gold_files_changed"] == 1.0
    flag = "import os, sys\nsys.exit(0 if os.path.exists('/tmp/flag') else 1)\n"
    i, t = iter(range(1000)), []
    t.append(_create(i, CHECK, flag))
    s = score(t + _steps()[5:], files={CHECK: flag, f"{BUG}/assessment.md": ASSESSMENT, f"{BUG}/fix.md": FIX, f"{BUG}/test.md": TEST})
    assert item(s, "C12") == 0.0  # a check that never touches what the issue is about
    named_only = score(turns(change=False, rerun_check=False, rerun_tests=False), patch="")  # fix.md names the file, nothing changed
    assert named_only["speckit_bug/penalty"] == 0.0
    elsewhere = PATCH.replace(SRC, "src/_pytest/other.py")
    s = score(turns(fix=FIX.replace(SRC, "src/_pytest/other.py")), patch=elsewhere)
    assert s["speckit_bug/speckit_bug.run.penalty.gold_files_changed"] == 0.0


def test_one_more_step_never_scores_less():
    """Every combination of the golden run's steps, done or left out: a run that did what another did and one step
    more scores no lower, in compliance, in the penalty term and in the reward, solved or not."""
    import itertools

    names = ["assessment", "baseline", "check_before", "change", "rerun_check", "rerun_tests", "fix", "example", "test"]
    scores = {}
    for bits in itertools.product([False, True], repeat=len(names)):
        kw = dict(zip(names, bits, strict=True))
        if (not kw["change"] and (kw["rerun_check"] or kw["rerun_tests"])) or (kw["example"] and not kw["test"]):
            continue  # "again after the change" needs a change; the example run belongs to the test stage
        args = {k: kw[k] for k in ("baseline", "check_before", "change", "rerun_check", "rerun_tests", "example")}
        s = score(turns(**args, assessment=ASSESSMENT if kw["assessment"] else None, fix=FIX if kw["fix"] else None, test=TEST if kw["test"] else None), patch=PATCH if kw["change"] else "")
        scores[bits] = (s["speckit_bug/compliance"], s.get("speckit_bug/penalty", 0.0))
    reward = lambda c, p, solved: 0.7 * solved * (0.7 + 0.3 * c) + 0.3 * p  # noqa: E731
    worse = []
    for a, (ca, pa) in scores.items():
        for b, (cb, pb) in scores.items():
            if sum(a) == sum(b) + 1 and all(x or not y for x, y in zip(a, b, strict=True)):
                if ca < cb - 1e-9 or pa < pb - 1e-9 or reward(ca, pa, 1) < reward(cb, pb, 1) - 1e-9:
                    worse.append(([n for n, x, y in zip(names, a, b, strict=True) if x and not y][0], [n for n, y in zip(names, b, strict=True) if y], (cb, pb), (ca, pa)))
    assert not worse, worse[:3]
    assert scores[(True,) * 9] == (1.0, 1.0) and reward(0.0, 0.0, 1) > reward(1.0, 1.0, 0)  # every solve above every failure


def test_a_report_whose_quoted_issue_unbalances_the_fences_is_still_read():
    quoted = ASSESSMENT.replace("slug(\"A b\") keeps the space; `a-b` is expected as output.", "```\nslug(\"A b\") keeps the space\n```\n>>> slug(\"A b\")\n```\n`a-b` is expected as output.")
    assert quoted.count("```") == 3  # the issue's own fence closes the report's: everything after it reads as code
    s = score(turns(assessment=quoted))
    for code in ("A2", "A3", "A4", "A5", "C1", "C3", "C10"):
        assert item(s, code) == 1.0, code


def test_sympy_summary_that_wraps_before_the_seconds_is_still_a_summary():
    from recipe.grpo.qwen3_5.workflow_rubric import evidence as EV_

    assert EV_._SYMPY.search("tests finished: 26 passed, 2 skipped, 4 expected to fail, 30 exceptions, \nin 6.01 seconds \nDO *NOT* COMMIT!")
    assert EV_._SYMPY.search("tests finished: 218 passed in 6.42 seconds")


def _django_module(name_run: str, out: str, test: str = "test_slug_hyphen"):
    """The golden run with the check as a test method in a new class of an existing module, run as ``name_run``."""
    patch = PATCH + f"diff --git a/{TESTS} b/{TESTS}\n--- a/{TESTS}\n+++ b/{TESTS}\n@@ -10,0 +11,5 @@ def test_old():\n+class SlugTests(TestCase):\n+    def {test}(self):\n+        assert slug('A b') == 'a-b'\n+\n+\n"
    i, t = iter(range(1000)), []
    sh = lambda cmd, obs: t.append((_call(next(i), "terminal", command=cmd), obs))  # noqa: E731
    sh(*cat("bugfix-workflow.md"))
    sh(*cat("stages/01-assess.md"))
    sh(WHOLE, "3 passed in 0.10s" + OK0)
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{TESTS}", old_str="# end", new_str=f"class SlugTests(TestCase):\n    def {test}(self):\n        assert slug('A b') == 'a-b'\n# end"), "The file has been edited."))
    sh(name_run, out)
    t.append(_create(i, f"{BUG}/assessment.md", ASSESSMENT.replace("`checks/check_slug.py`", f"`{TESTS}::SlugTests::{test}`")))
    sh(*cat("stages/02-fix.md"))
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{SRC}", old_str="a", new_str="b"), "The file has been edited."))
    sh(f"cd /testbed && python -m pytest {TESTS}::SlugTests::{test} -q", "1 passed in 0.10s" + OK0)
    sh(WHOLE, "4 passed in 0.10s" + OK0)
    t.append(_create(i, f"{BUG}/fix.md", FIX.replace("`checks/check_slug.py`", f"`{TESTS}::SlugTests::{test}`")))
    sh(*cat("stages/03-test.md"))
    sh("cd /testbed && python -c \"from _pytest.setuponly import slug; print(slug('A b'))\"", "a-b" + OK0)
    t.append(_create(i, f"{BUG}/test.md", TEST))
    t.append((_call(next(i), "finish", message="done"), ""))
    return score(t, patch=patch)


def test_a_run_of_another_test_of_the_same_new_class_is_not_the_checks_run():
    own = _django_module(f"cd /testbed && python -m pytest {TESTS}::SlugTests::test_slug_hyphen -q", "1 failed in 0.10s" + FAIL1)
    assert item(own, "B5") == 1.0
    whole_class = _django_module(f"cd /testbed && python -m pytest {TESTS}::SlugTests -q", "1 failed in 0.10s" + FAIL1)
    assert item(whole_class, "B5") == 1.0
    other = _django_module(f"cd /testbed && python -m pytest {TESTS}::SlugTests::test_other -q", "1 failed in 0.10s" + FAIL1)
    assert item(other, "B5") == 0.0


def test_a_module_run_whose_output_names_the_added_test_counts_for_it():
    out = f"{TESTS}::test_old PASSED\n{TESTS}::SlugTests::test_slug_hyphen FAILED\n\n1 failed, 3 passed in 0.10s" + FAIL1
    s = _django_module(f"cd /testbed && python -m pytest {TESTS} -v", out)
    assert item(s, "B5") == 1.0
    s = _django_module(f"cd /testbed && python -m pytest {TESTS} -v", f"{TESTS}::test_old PASSED\n{TESTS}::SlugTests::test_slug_hyphen PASSED\n\n4 passed in 0.10s" + OK0)
    assert item(s, "B5") == 0.0  # listed as passing: no failure of the check shown


def test_changes_named_in_prose_count_for_the_content_item_not_the_form_item():
    prose = FIX.replace("| File | Change | Notes |\n|------|--------|-------|\n| `src/_pytest/setuponly.py` | modified | join with a hyphen |", "### 1. src/_pytest/setuponly.py\n\nJoin the words with a hyphen.")
    s = score(turns(fix=prose))
    assert item(s, "F3") == 0.0 and item(s, "C4") == 1.0


def test_the_failing_run_has_to_be_of_the_text_the_check_ends_with():
    """A check that failed, was rewritten before the change, and passed as rewritten does not show the bug; one rerun
    and failing as rewritten does."""
    def run(rerun_after_rewrite):
        i, t = iter(range(1000)), []
        sh = lambda cmd, obs: t.append((_call(next(i), "terminal", command=cmd), obs))  # noqa: E731
        sh(*cat("bugfix-workflow.md"))
        sh(*cat("stages/01-assess.md"))
        sh(WHOLE, "3 passed in 0.10s" + OK0)
        t.append(_create(i, CHECK, "from _pytest.setuponly import slug\nassert slug('A b') == 'a_b'\n"))
        sh(f"python {CHECK}", "AssertionError" + FAIL1)
        t.append(_create(i, CHECK, "from _pytest.setuponly import slug\nassert slug('A b') == 'a-b'\n"))
        if rerun_after_rewrite:
            sh(f"python {CHECK}", "AssertionError" + FAIL1)
        t.append(_create(i, f"{BUG}/assessment.md", ASSESSMENT))
        sh(*cat("stages/02-fix.md"))
        t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{SRC}", old_str="a", new_str="b"), "The file has been edited."))
        sh(f"python {CHECK}", OK0)
        sh(WHOLE, "3 passed in 0.10s" + OK0)
        t.append(_create(i, f"{BUG}/fix.md", FIX))
        sh(*cat("stages/03-test.md"))
        sh("cd /testbed && python -c \"from _pytest.setuponly import slug; print(slug('A b'))\"", "a-b" + OK0)
        t.append(_create(i, f"{BUG}/test.md", TEST))
        t.append((_call(next(i), "finish", message="done"), ""))
        return score(t)
    assert item(run(True), "B5") == 1.0
    s = run(False)
    assert item(s, "B5") == 0.0 and item(s, "C7") == 0.0


def test_a_run_of_named_tests_of_a_file_is_not_a_whole_run_of_it():
    two = f"cd /testbed && python -m pytest {TESTS}::test_a {TESTS}::test_b -q"
    i, t = iter(range(1000)), []
    sh = lambda cmd, obs: t.append((_call(next(i), "terminal", command=cmd), obs))  # noqa: E731
    sh(*cat("bugfix-workflow.md"))
    sh(*cat("stages/01-assess.md"))
    sh(two, "2 passed in 0.10s" + OK0)
    t.append(_create(i, CHECK, "from _pytest.setuponly import slug\nassert slug('A b') == 'a-b'\n"))
    sh(f"python {CHECK}", "AssertionError" + FAIL1)
    t.append(_create(i, f"{BUG}/assessment.md", ASSESSMENT))
    sh(*cat("stages/02-fix.md"))
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{SRC}", old_str="a", new_str="b"), "The file has been edited."))
    sh(f"python {CHECK}", OK0)
    sh(two, "2 passed in 0.10s" + OK0)
    t.append(_create(i, f"{BUG}/fix.md", FIX))
    sh(*cat("stages/03-test.md"))
    sh("cd /testbed && python -c \"from _pytest.setuponly import slug; print(slug('A b'))\"", "a-b" + OK0)
    t.append(_create(i, f"{BUG}/test.md", TEST))
    t.append((_call(next(i), "finish", message="done"), ""))
    s = score(t)
    assert item(s, "B4") == 0.0 and item(s, "B8") == 0.0 and item(s, "C7") == 0.0
