"""SWE-Gym ``tests/test.sh``: what sits where the test patch creates a file is removed before eval.sh.

pytest recipe/grpo/qwen3_5/tests/test_swegym_verifier.py
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RECIPE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RECIPE.parents[2]))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prepare = _load("prepare_swegym_verifier_under_test", RECIPE / "scripts" / "prepare_swegym.py")

# One file changed, one created (its name needs quoting in a shell), one changed again.
TEST_PATCH = """diff --git a/tests/test_old.py b/tests/test_old.py
--- a/tests/test_old.py
+++ b/tests/test_old.py
@@ -1 +1,2 @@
 base
+official
diff --git a/tests/new dir/test_new.py b/tests/new dir/test_new.py
new file mode 100644
--- /dev/null
+++ b/tests/new dir/test_new.py
@@ -0,0 +1,2 @@
+official
+new file mode 100644
diff --git a/tests/data.txt b/tests/data.txt
--- a/tests/data.txt
+++ b/tests/data.txt
@@ -1 +1 @@
-base
+new file mode 100644
"""
CHANGES_ONLY = TEST_PATCH.split("diff --git a/tests/new dir/")[0]


def test_created_files_are_the_new_file_sections_only():
    # "new file mode" as a line of a hunk is content, not a header
    assert prepare.created_by_test_patch(TEST_PATCH) == ["tests/new dir/test_new.py"]
    assert prepare.created_by_test_patch(CHANGES_ONLY) == []


def test_test_sh_removes_created_files_before_eval_sh():
    sh = prepare.render_test_sh({"instance_id": "x", "test_patch": TEST_PATCH})
    rm = "rm -rf -- 'tests/new dir/test_new.py'\n"
    assert sh.count(rm) == 1 and "@@" not in sh
    assert sh.index("cd /testbed") < sh.index(rm) < sh.index("bash /tests/eval.sh")
    assert "tests/test_old.py" not in sh and "tests/data.txt" not in sh  # eval.sh's git checkout restores those


def test_test_sh_without_created_files_is_the_plain_script():
    sh = prepare.render_test_sh({"instance_id": "x", "test_patch": CHANGES_ONLY})
    assert sh == prepare.TEST_SH.replace(prepare.REMOVE_CREATED, "") and "rm -rf" not in sh


@pytest.mark.parametrize("path", ["../outside.py", "tests/../../outside.py", "/etc/passwd"])
def test_a_created_path_outside_the_repository_is_refused(path):
    patch = f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1 @@\n+x\n"
    with pytest.raises(ValueError, match="outside the repository"):
        prepare.render_test_sh({"instance_id": "x", "test_patch": patch})


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
@pytest.mark.parametrize("agent_stages", [False, True])
def test_test_patch_applies_over_a_file_the_agent_left_at_a_created_path(tmp_path, agent_stages):
    def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=tmp_path, capture_output=True, text=True, check=check)

    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_old.py").write_text("base\n")
    (tmp_path / "tests" / "data.txt").write_text("base\n")
    git("init", "-q", ".")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    patch = tmp_path.parent / f"{tmp_path.name}.diff"
    patch.write_text(TEST_PATCH)

    # the agent: its own tests in the existing module and at the path the test patch creates
    (tmp_path / "tests" / "test_old.py").write_text("base\nagent\n")
    (tmp_path / "tests" / "new dir").mkdir()
    (tmp_path / "tests" / "new dir" / "test_new.py").write_text("agent\n")
    if agent_stages:
        git("add", "-A")

    reset = ["checkout", base, "tests/test_old.py", "tests/data.txt"]  # eval.sh: the files the test patch changes
    git(*reset)
    refused = git("apply", "--check", str(patch), check=False)
    assert refused.returncode != 0 and "already exists" in refused.stderr  # eval.sh alone: no test of the patch is applied

    sh = prepare.render_test_sh({"instance_id": "x", "test_patch": TEST_PATCH})
    rm = next(line for line in sh.split("\n") if line.startswith("rm -rf -- "))
    subprocess.run(["bash", "-c", rm], cwd=tmp_path, check=True)
    git(*reset)
    git("apply", "-v", str(patch))
    assert (tmp_path / "tests" / "new dir" / "test_new.py").read_text() == "official\nnew file mode 100644\n"
    assert (tmp_path / "tests" / "test_old.py").read_text() == "base\nofficial\n"
