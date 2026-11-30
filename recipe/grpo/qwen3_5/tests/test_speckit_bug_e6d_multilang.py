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
