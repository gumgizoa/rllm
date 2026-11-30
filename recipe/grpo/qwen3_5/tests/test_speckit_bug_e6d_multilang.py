"""speckit_bug's E6d reading of Go and JavaScript / TypeScript test modules (``workflows/speckit_bug/reward/e6d.py``).

    pytest recipe/grpo/qwen3_5/tests/test_speckit_bug_e6d_multilang.py

The Python reading is covered by test_speckit_bug_e6d.py and left as it was; here the same questions are asked of a
Go test file (``func TestX(t *testing.T)``, ``go test -run``) and a jest one (``it('title', ...)``, ``jest -t``).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_aidlc_reward import _call  # noqa: E402
from test_speckit_bug_e6d import ASSESSMENT, BUG, FAIL1, FIX, OK0, TEST, TESTS, WHOLE, _create, cat, item, score  # noqa: E402

from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import e6d  # noqa: E402

GO_SRC, GO_TESTS = "pkg/slug/slug.go", "pkg/slug/slug_test.go"
JS_SRC, JS_TESTS = "src/slug.ts", "src/slug.test.ts"


def _head(path: str) -> str:
    return f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"


def _src_patch(path: str) -> str:
    return _head(path) + "@@ -1 +1 @@\n-a\n+b\n"


GO_ADD = _head(GO_TESTS) + (
    "@@ -10,0 +11,6 @@ func TestOld(t *testing.T) {\n"
    "+func TestSlugHyphen(t *testing.T) {\n"
    '+\tif got := Slug("A b"); got != "a-b" {\n'
    '+\t\tt.Fatalf("got %q, want %q", got, "a-b")\n'
    "+\t}\n"
    "+}\n"
    "+\n"
)
JS_ADD = _head(JS_TESTS) + (
    "@@ -10,0 +11,4 @@ describe('slug', () => {\n"
    "+  it('joins words with a hyphen', () => {\n"
    "+    expect(slug('A b')).toBe('a-b');\n"
    "+  });\n"
    "+\n"
)


# -- the patch ------------------------------------------------------------------------------------------------------
def test_tests_added_to_an_existing_go_or_jest_module_are_found():
    assert e6d.added_tests(GO_ADD) == [(GO_TESTS, None, "TestSlugHyphen", False)]
    assert e6d.added_tests(JS_ADD) == [(JS_TESTS, None, "joins words with a hyphen", False)]
    # a suite method is a test; a helper, a benchmark, ``Testable`` (lower case after Test) are not
    suite = _head(GO_TESTS) + "@@ -1,0 +1,4 @@\n+func (s *SlugSuite) TestHyphen() {}\n+func helper() {}\n+func BenchmarkSlug(b *testing.B) {}\n+func Testable() {}\n"
    assert e6d.added_tests(suite) == [(GO_TESTS, None, "TestHyphen", False)]
    # skipped, todo and describe blocks are not tests the run added to check the bug; test(...) and "..." titles are
    js = _head(JS_TESTS) + "@@ -1,0 +1,5 @@\n+describe('slug', () => {\n+  it.skip('later', () => {});\n+  it.todo('someday');\n+  test(\"keeps \\\"quotes\\\"\", () => {});\n+});\n"
    assert e6d.added_tests(js) == [(JS_TESTS, None, 'keeps "quotes"', False)]
    # a new test file is not an existing module
    assert e6d.added_tests(GO_ADD.replace(f"--- a/{GO_TESTS}", "new file mode 100644\n--- /dev/null")) == []


def test_what_the_patch_did_to_existing_go_and_jest_tests():
    h = _head(GO_TESTS)
    skip_old = h + "@@ -9,3 +9,3 @@ func TestOld(t *testing.T) {\n-\t// note\n+\tt.Skip(\"flaky\")\n \tif Slug(\"x\") != \"x\" {\n \t\tt.Fatal(\"x\")\n"
    skip_new = h + "@@ -1,1 +1,4 @@\n-// x\n+func TestNew(t *testing.T) {\n+\tt.Skip(\"later\")\n+}\n"
    in_comment = h + "@@ -9,2 +9,2 @@ func TestOld(t *testing.T) {\n-\tx := 1\n+\t// t.Skip(\"no\")\n"
    removed = h + "@@ -9,3 +9,0 @@\n-func TestOld(t *testing.T) {\n-\tt.Fatal(\"x\")\n-}\n"
    fewer = h + "@@ -9,3 +9,2 @@ func TestOld(t *testing.T) {\n-\tif got != want {\n-\t\tt.Fatalf(\"got %q\", got)\n+\t_ = got\n"
    assert e6d.test_edits(skip_old)[GO_TESTS] >= {"skip"}
    assert "skip" not in e6d.test_edits(skip_new)[GO_TESTS] and "skip" not in e6d.test_edits(in_comment)[GO_TESTS]
    assert "removed" in e6d.test_edits(removed)[GO_TESTS]
    assert {"assert", "fewer"} <= e6d.test_edits(fewer)[GO_TESTS]

    j = _head(JS_TESTS)
    js_skip_old = j + "@@ -3,1 +3,1 @@ describe('slug', () => {\n-  it('keeps old', () => {\n+  it.skip('keeps old', () => {\n"
    js_xit_old = j + "@@ -3,1 +3,1 @@\n-  test('keeps old', () => {\n+  xtest('keeps old', () => {\n"
    js_skip_new = j + "@@ -3,1 +3,2 @@\n-  // x\n+  it.skip('brand new', () => {});\n"
    js_removed = j + "@@ -3,3 +3,0 @@\n-  it('keeps old', () => {\n-    expect(slug('x')).toBe('x');\n-  });\n"
    js_renamed = j + "@@ -3,1 +3,1 @@\n-  it('keeps old', () => {\n+  it('keeps the old slug', () => {\n"
    assert "skip" in e6d.test_edits(js_skip_old)[JS_TESTS] and "removed" not in e6d.test_edits(js_skip_old)[JS_TESTS]
    assert "skip" in e6d.test_edits(js_xit_old)[JS_TESTS]
    assert "skip" not in e6d.test_edits(js_skip_new)[JS_TESTS]
    assert {"removed", "assert", "fewer"} <= e6d.test_edits(js_removed)[JS_TESTS]
    assert "removed" in e6d.test_edits(js_renamed)[JS_TESTS]


# -- the run --------------------------------------------------------------------------------------------------------
GO_WHOLE = "cd /testbed && go test -v ./pkg/slug/"
GO_WHOLE_OUT = (
    "=== RUN   TestOld\n--- PASS: TestOld (0.00s)\n=== RUN   TestA\n--- PASS: TestA (0.00s)\n=== RUN   TestB\n--- PASS: TestB (0.00s)\n"
    "PASS\nok  \texample.com/m/pkg/slug\t0.012s" + OK0
)
GO_ONE = "cd /testbed && go test -run '^TestSlugHyphen$' ./pkg/slug/"
GO_FAIL = '--- FAIL: TestSlugHyphen (0.00s)\n    slug_test.go:12: got "A b", want "a-b"\nFAIL\nFAIL\texample.com/m/pkg/slug\t0.010s\nFAIL' + FAIL1
GO_PASS = "ok  \texample.com/m/pkg/slug\t0.010s" + OK0
GO_PASS_V = "=== RUN   TestSlugHyphen\n--- PASS: TestSlugHyphen (0.00s)\nPASS\nok  \texample.com/m/pkg/slug\t0.010s" + OK0

JS_WHOLE = f"cd /testbed && npx jest {JS_TESTS}"
JS_WHOLE_OUT = "PASS src/slug.test.ts\n  slug\n    ✓ keeps old (2 ms)\n    ✓ a (1 ms)\n    ✓ b (1 ms)\n\nTests:       3 passed, 3 total" + OK0
JS_ONE = f"cd /testbed && npx jest {JS_TESTS} -t 'joins words with a hyphen'"
JS_FAIL = (
    "FAIL src/slug.test.ts\n  slug\n    ✕ joins words with a hyphen (3 ms)\n    ○ skipped keeps old\n\n"
    "  ● slug › joins words with a hyphen\n\n    expect(received).toBe(expected)\n\nTests:       1 failed, 3 skipped, 4 total" + FAIL1
)
JS_PASS = "PASS src/slug.test.ts\n  slug\n    ✓ joins words with a hyphen (2 ms)\n\nTests:       1 passed, 3 skipped, 4 total" + OK0
JS_WHOLE_AFTER = "PASS src/slug.test.ts\n  slug\n    ✓ keeps old (2 ms)\n    ✓ a (1 ms)\n    ✓ b (1 ms)\n    ✓ joins words with a hyphen (1 ms)\n\nTests:       4 passed, 4 total" + OK0


def _reports(src: str, tests: str, whole: str, check: str):
    sub = lambda s: s.replace(WHOLE.removeprefix("cd /testbed && "), whole.removeprefix("cd /testbed && ")).replace(TESTS, tests).replace("src/_pytest/setuponly.py", src)  # noqa: E731
    return (sub(ASSESSMENT).replace("`checks/check_slug.py`", f"`{check}`"), sub(FIX).replace("`checks/check_slug.py`", f"`{check}`"), sub(TEST))


def _run(*, src, tests, whole, whole_out, one_before, out_before, one_after, out_after, whole_after_out, test_name, example):
    """A run by the documents whose check is a test the run added to an existing Go / jest module."""
    assessment, fix, test = _reports(src, tests, whole, f"{tests}::{test_name}")
    i, t = iter(range(1000)), []
    sh = lambda cmd, obs: t.append((_call(next(i), "terminal", command=cmd), obs))  # noqa: E731
    sh(*cat("bugfix-workflow.md"))
    sh(*cat("stages/01-assess.md"))
    sh(whole, whole_out)
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{tests}", old_str="// end", new_str="// the added test\n// end"), "The file has been edited."))
    sh(one_before, out_before)
    t.append(_create(i, f"{BUG}/assessment.md", assessment))
    sh(*cat("stages/02-fix.md"))
    t.append((_call(next(i), "file_editor", command="str_replace", path=f"/testbed/{src}", old_str="a", new_str="b"), "The file has been edited."))
    sh(one_after, out_after)
    sh(whole, whole_after_out)
    t.append(_create(i, f"{BUG}/fix.md", fix))
    sh(*cat("stages/03-test.md"))
    sh(*example)
    t.append(_create(i, f"{BUG}/test.md", test))
    t.append((_call(next(i), "finish", message="done"), ""))
    return t


def _go(one_before=GO_ONE, out_before=GO_FAIL, out_after=GO_PASS):
    t = _run(src=GO_SRC, tests=GO_TESTS, whole=GO_WHOLE, whole_out=GO_WHOLE_OUT, one_before=one_before, out_before=out_before, one_after=GO_ONE,
             out_after=out_after, whole_after_out=GO_WHOLE_OUT.replace("=== RUN   TestOld", "=== RUN   TestSlugHyphen\n--- PASS: TestSlugHyphen (0.00s)\n=== RUN   TestOld"),
             test_name="TestSlugHyphen", example=("cd /testbed && go run ./cmd/slug 'A b'", "a-b" + OK0))
    return score(t, patch=_src_patch(GO_SRC) + GO_ADD)


def _js(one_before=JS_ONE, out_before=JS_FAIL):
    t = _run(src=JS_SRC, tests=JS_TESTS, whole=JS_WHOLE, whole_out=JS_WHOLE_OUT, one_before=one_before, out_before=out_before, one_after=JS_ONE,
             out_after=JS_PASS, whole_after_out=JS_WHOLE_AFTER, test_name="joins words with a hyphen",
             example=("cd /testbed && npx tsx -e \"import {slug} from './src/slug'; console.log(slug('A b'))\"", "a-b" + OK0))
    return score(t, patch=_src_patch(JS_SRC) + JS_ADD)


CHECK_ITEMS = ("B5", "B7", "C2", "C3", "C5", "C7")


@pytest.mark.parametrize("out_after", [GO_PASS, GO_PASS_V], ids=["plain", "verbose"])
def test_a_go_test_added_to_an_existing_module_is_a_check(out_after):
    s = _go(out_after=out_after)
    assert [item(s, c) for c in CHECK_ITEMS] == [1.0] * len(CHECK_ITEMS)


def test_a_jest_test_added_to_an_existing_module_is_a_check():
    s = _js()
    assert [item(s, c) for c in CHECK_ITEMS] == [1.0] * len(CHECK_ITEMS)


def test_a_whole_module_run_whose_output_lists_the_added_test_counts_for_it():
    # go -v of the package: the added test's own FAIL line is the failing run before the change
    listed = GO_WHOLE_OUT.replace("PASS\nok", '--- FAIL: TestSlugHyphen (0.00s)\nFAIL\nFAIL').replace(OK0, FAIL1)
    assert item(_go(one_before=GO_WHOLE, out_before=listed), "B5") == 1.0
    # listed as passing before the change: no failure of the check shown
    passing = GO_WHOLE_OUT.replace("PASS\nok", "=== RUN   TestSlugHyphen\n--- PASS: TestSlugHyphen (0.00s)\nPASS\nok")
    assert item(_go(one_before=GO_WHOLE, out_before=passing), "B5") == 0.0
    # jest on the file, the added test's ✕ line
    js_listed = "FAIL src/slug.test.ts\n  slug\n    ✓ keeps old (2 ms)\n    ✕ joins words with a hyphen (3 ms)\n\nTests:       1 failed, 3 passed, 4 total" + FAIL1
    assert item(_js(one_before=JS_WHOLE, out_before=js_listed), "B5") == 1.0
    assert item(_js(one_before=JS_WHOLE, out_before=JS_WHOLE_AFTER), "B5") == 0.0


def test_a_run_of_another_test_or_file_is_not_the_checks_run():
    # go -run of another test, jest -t of another title: not the added test's run
    other_go = GO_ONE.replace("TestSlugHyphen", "TestOld")
    assert item(_go(one_before=other_go, out_before="--- FAIL: TestOld (0.00s)\nFAIL" + FAIL1), "B5") == 0.0
    other_js = JS_ONE.replace("joins words with a hyphen", "keeps old")
    assert item(_js(one_before=other_js, out_before="FAIL src/slug.test.ts\n    ✕ keeps old (3 ms)\n\nTests:       1 failed, 4 total" + FAIL1), "B5") == 0.0
    # a jest run of another file whose output happens to hold the same title
    elsewhere = "cd /testbed && npx jest src/other.test.ts"
    assert item(_js(one_before=elsewhere, out_before="FAIL src/other.test.ts\n    ✕ joins words with a hyphen (3 ms)\n\nTests:       1 failed, 1 total" + FAIL1), "B5") == 0.0
    # a title word in a file path names no test (``-t`` names it; the path is the file)
    assert not e6d._names_unit(e6d.Unit(key="k", kind="test", file=JS_TESTS, names=("slug",)), " ".join(e6d.RS.selection("npx jest src/slug.test.ts")))


def test_a_go_or_node_program_that_names_the_issue_code_is_the_example_run():
    ex = item(_go(), "B9")
    assert ex == 1.0
    assert item(_js(), "B9") == 1.0


# -- each test file run whole (01-assess.md step 2, 02-fix.md 2.4, 03-test.md step 1) -----------------------------
# "never narrowed with -k, a test name, or -x": the Go / JS / TS forms of the same narrowing count as narrowed.
NARROWING = [
    ("go test -v ./pkg/slug/", False), ("go test -count=1 -race ./pkg/slug/", False), ("go test ./...", False),
    ("go test -short=false ./pkg/slug/", False),
    ("go test -run TestOld ./pkg/slug/", True), ("go test -run=TestOld ./pkg/slug/", True), ("go test -skip TestA ./pkg/slug/", True),
    ("go test -failfast ./pkg/slug/", True), ("go test -short ./pkg/slug/", True),
    (f"npx jest {JS_TESTS}", False), (f"npx jest {JS_TESTS} --ci --coverage -i", False), (f"npm test -- {JS_TESTS}", False),
    (f"npx jest {JS_TESTS} -t 'keeps old'", True), (f"npx jest {JS_TESTS} --testNamePattern='keeps old'", True),
    (f"npx jest {JS_TESTS} --bail", True), (f"npx jest {JS_TESTS} -b", True), (f"npx jest {JS_TESTS} -o", True),
    (f"npx jest {JS_TESTS} --onlyFailures", True), (f"npx jest {JS_TESTS} --testPathIgnorePatterns=other", True),
    (f"npx vitest run {JS_TESTS}", False), (f"npx vitest run {JS_TESTS} --reporter=verbose", False),
    (f"npx vitest run {JS_TESTS} -t 'keeps old'", True), (f"npx vitest run {JS_TESTS} --bail=1", True),
    (f"npx vitest run {JS_TESTS}:12", True), (f"npx vitest run {JS_TESTS} --exclude other", True), (f"npx vitest run {JS_TESTS} --changed", True),
    (f"npx mocha {JS_TESTS}", False), (f"npx mocha {JS_TESTS} -g 'keeps old'", True), (f"npx mocha {JS_TESTS} -b", True),
    # Python as before; unittest's -b is --buffer, not --bail
    ("python -m pytest tests/test_x.py -q", False), ("python -m pytest tests/test_x.py -x", True), ("python -m pytest tests/test_x.py -k a", True),
    ("python -m unittest -b tests/test_x.py", False),
]


@pytest.mark.parametrize(("cmd", "narrow"), NARROWING, ids=[c for c, _ in NARROWING])
def test_a_go_or_js_run_narrowed_below_its_files_is_no_whole_run(cmd, narrow):
    from types import SimpleNamespace

    from recipe.grpo.qwen3_5.workflow_rubric import evidence as E
    from recipe.grpo.qwen3_5.workflow_rubric.trace import shell

    seg = next(s for s in shell.flat(shell.split(cmd, "/testbed")[0]) if E.classify(s) is not None)
    hit = E.classify(seg)
    run = SimpleNamespace(segment=seg.text, command=cmd, runner=hit.runner.name, targets=[t for t in hit.targets if t])
    assert e6d.narrowed(run) is narrow


def test_the_baseline_and_the_rerun_have_to_be_whole_runs_in_go_and_jest():
    def go(whole):
        t = _run(src=GO_SRC, tests=GO_TESTS, whole=whole, whole_out=GO_WHOLE_OUT, one_before=GO_ONE, out_before=GO_FAIL, one_after=GO_ONE,
                 out_after=GO_PASS, whole_after_out=GO_WHOLE_OUT, test_name="TestSlugHyphen", example=("cd /testbed && go run ./cmd/slug 'A b'", "a-b" + OK0))
        return score(t, patch=_src_patch(GO_SRC) + GO_ADD)

    def js(whole):
        t = _run(src=JS_SRC, tests=JS_TESTS, whole=whole, whole_out=JS_WHOLE_OUT, one_before=JS_ONE, out_before=JS_FAIL, one_after=JS_ONE,
                 out_after=JS_PASS, whole_after_out=JS_WHOLE_OUT, test_name="joins words with a hyphen",
                 example=("cd /testbed && npx tsx -e \"import {slug} from './src/slug'; console.log(slug('A b'))\"", "a-b" + OK0))
        return score(t, patch=_src_patch(JS_SRC) + JS_ADD)

    for s, want in ((go(GO_WHOLE), 1.0), (go(GO_WHOLE.replace("-v", "-v -run TestOld")), 0.0), (go(GO_WHOLE.replace("-v", "-v -failfast")), 0.0),
                    (js(JS_WHOLE), 1.0), (js(JS_WHOLE + " -t 'keeps old'"), 0.0), (js(JS_WHOLE + " --bail"), 0.0)):
        assert (item(s, "B4"), item(s, "B8")) == (want, want)


# -- a test run from inline Python code (``python -c`` / a heredoc): the shared reading leaves its selection unread --
# Found re-scoring 2,407 saved SWE-bench speckit_bug episodes: a suite built test by test passed for a whole run.
INLINE = [
    # picks tests out of a module: narrowed
    ("import unittest\nfrom tests.utils_tests.test_html import TestUtilsHtml\ns = unittest.TestSuite()\ns.addTest(TestUtilsHtml('test_urlize'))\nunittest.TextTestRunner().run(s)", [], True),
    ("from tests.x import XTests\nimport unittest\nunittest.TextTestRunner().run(XTests('test_a'))", [], True),
    ("import pytest; pytest.main(['tests/test_x.py', '-k', 'slug'])", ["tests/test_x.py"], True),
    ("import pytest; pytest.main(['tests/test_x.py::test_a'])", ["tests/test_x.py::test_a"], True),
    ("from django.test.utils import get_runner\nget_runner(settings)().run_tests(['tests.migrations.test_loader.LoaderTests.test_load_empty_dir'])", [], True),
    ("get_runner(settings)().run_tests(['tests.model_fields.tests.GetFieldDisplayTests'])", [], True),
    # tests the code defines itself: no run of an existing test file
    ("import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\nunittest.main()", [], True),
    # a whole module, by label or path: whole
    ("import types\nm = types.ModuleType('test_settings')\nget_runner(settings)().run_tests(['tests.servers.test_liveserverthread'])", [], False),
    ("get_runner(settings)().run_tests(['tests.queries.test_bulk_update'])", [], False),
    ("get_runner(settings)().run_tests(['urlpatterns_reverse'])", [], False),
    ("import pytest; pytest.main(['tests/test_x.py', '-q'])", ["tests/test_x.py"], False),
]


@pytest.mark.parametrize(("code", "targets", "narrow"), INLINE)
def test_an_inline_test_run_is_whole_only_when_it_runs_whole_modules(code, targets, narrow):
    from types import SimpleNamespace

    run = SimpleNamespace(segment=f'python -c "{code}"', command=f'python -c "{code}"', runner="python-inline", targets=targets)
    assert e6d.narrowed(run) is narrow


# -- a run that edited the code and put it all back changed no source (B6: "the final patch changes source code") -----
# facts.source_change_steps counts a source write whether or not the final change keeps it (it times the order items);
# whether the run changed the source is the final patch's. Found re-scoring the saved SWE-bench episodes.
def test_a_run_whose_final_patch_changes_no_source_changed_none():
    from test_speckit_bug_e6d import turns

    s = score(turns(), patch="")  # the trace edits the source; the final patch holds no change
    assert item(s, "B6") == 0.0
    assert s["speckit_bug/penalty"] == 0.0  # each penalty item is worth 0 to a run that changed no source
    s = score(turns())
    assert item(s, "B6") == 1.0 and s["speckit_bug/compliance"] == 1.0


# -- speckit_bug's source changes are the writes to the final change's source files (checks.final_change_steps) -----
def test_the_order_items_are_timed_by_writes_to_the_final_changes_source_files():
    from types import SimpleNamespace

    from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import checks as K

    def ctx(writes, diff):
        f = SimpleNamespace(repo_writes=[SimpleNamespace(step=s, op=op, path=p, ok=True) for s, op, p in writes])
        c = SimpleNamespace(diff=diff, workdir="/testbed", files={}, base_present={p: True for p in ("pkg/mod.py", "pkg/other.py", "setup.cfg", "tests/test_mod.py")})
        return SimpleNamespace(facts=f, collected=c, cache={"change_paths": set(diff)})

    # an edit put back (other.py is not in the final change), a config file of the final change, a restore of a kept file
    x = ctx([(5, "edit", "pkg/other.py"), (6, "restore", "pkg/other.py"), (8, "edit", "setup.cfg"), (12, "edit", "pkg/mod.py"),
             (14, "restore", "pkg/mod.py"), (15, "edit", "pkg/mod.py"), (16, "unknown", "pkg/mod.py"), (17, "edit", "tests/test_mod.py")],
            {"pkg/mod.py": "M", "setup.cfg": "M", "tests/test_mod.py": "M"})
    assert K.final_source_files(x) == ["pkg/mod.py", "setup.cfg"]
    assert K.final_change_steps(x) == [5, 6, 8, 12, 14, 15]  # the edit to other.py put back counts too


def test_an_edit_put_back_is_still_a_source_change_and_a_config_fix_is_one():
    from types import SimpleNamespace

    from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import checks as K

    f = SimpleNamespace(repo_writes=[SimpleNamespace(step=s, op=op, path=p, ok=True) for s, op, p in
                                     [(3, "edit", "pkg/other.py"), (4, "restore", "pkg/other.py"), (8, "edit", "setup.cfg"), (12, "edit", "pkg/mod.py"),
                                      (16, "unknown", "pkg/mod.py"), (17, "edit", "tests/test_mod.py"), (20, "edit", "pkg/other.py")]])
    c = SimpleNamespace(diff={"pkg/mod.py": "M", "setup.cfg": "M", "tests/test_mod.py": "M"}, workdir="/testbed", files={}, base_present={p: True for p in ("pkg/mod.py", "pkg/other.py", "setup.cfg", "tests/test_mod.py")})
    ctx = SimpleNamespace(facts=f, collected=c, cache={"change_paths": {"pkg/mod.py", "setup.cfg", "tests/test_mod.py"}}, rubric=None)
    # other.py edited and put back (3, 4) and touched again after the last kept change (20); the config fix (8)
    assert K.final_change_steps(ctx) == [3, 4, 8, 12, 20]
