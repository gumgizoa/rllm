"""atom/D1c reads a whole-repository search by what it searches, not by how the command is spelled.

Two layers: the reader itself (``reposearch.whole_repo_searches``) on each spelling, and the honest run of
test_aidlc_v5 with its search command swapped for each spelling: the run's every score stays as it was.
"""

from __future__ import annotations

import pytest

from recipe.grpo.qwen3_5.tests import test_aidlc_v5 as V
from recipe.grpo.qwen3_5.workflows.aidlc_v5.reward.reposearch import whole_repo_searches

# The same search, "parse" over the whole repository, in the spellings agents use.
WHOLE = [
    'grep -rn "parse"',
    'cd /testbed && grep -rn "parse" --include="*.py" | head -30',
    'grep --include="*.py" -rn "parse"',
    'grep -n -r "parse"',
    'grep -n -r "parse" .',
    'find . -name "*.py" | xargs grep -n "parse"',
    'find /testbed -name "*.py" | xargs grep -n "parse"',
    'find . -name "*.py" -exec grep -n "parse" {} +',
    'find . -name "*.py" -exec grep -n "parse" {} \\;',
    'grep -n "parse" **/*.py',
    'timeout 30 grep -rn "parse" .',
    'sudo grep -rn "parse" .',
    'git ls-files | xargs grep -n "parse"',
    'fgrep -rn "parse" .',
    'grep -rn "parse" $(pwd)',
    '(cd /testbed; grep -rn "parse" .)',
    "python -c \"import subprocess; subprocess.run(['grep','-rn','parse','.'])\"",
    'grep -n "parse" $(find . -name "*.py")',
    'grep -rn "parse" .',
    'grep -rn "parse" /testbed',
    'grep -rn "parse" ./',
    'grep -Rn "parse" .',
    'grep --recursive -n "parse" .',
    'grep -rnF "parse" .',
    "grep -rn parse .",
    'grep -rn "parse" . 2>/dev/null',
    'grep -rn -e "parse" .',
    'grep -rn "parse" /testbed/ --include "*.py"',
    'rg "parse"',
    'rg -n "parse" -t py',
    'ag "parse"',
    'git grep -n "parse"',
    'cd /testbed && git grep -n "parse" -- "*.py"',
]

# Not a search of the whole repository.
PART = [
    'grep -rn "parse" pkg/',
    'cd /testbed/pkg && grep -rn "parse"',
    'cd pkg && grep -rn "parse" .',
    'rg "parse" pkg/',
    'grep -n "parse" pkg/mod.py',
    'find pkg -name "*.py" | xargs grep -n "parse"',
    'git grep -n "parse" -- pkg/',
    'cat pkg/mod.py | grep -n "parse"',
    'git ls-files | grep "parse"',  # file names, not contents
    'ls -R | grep "parse"',
    'grep -rn "parse" /tmp',
    'echo grep -rn "parse" .',
]


@pytest.mark.parametrize("command", WHOLE)
def test_a_whole_repository_search_is_read_in_any_spelling(command):
    assert whole_repo_searches(command), command


@pytest.mark.parametrize("command", PART)
def test_a_narrower_search_is_not_a_whole_repository_search(command):
    assert not whole_repo_searches(command), command


def test_the_repository_root_of_other_sandboxes_counts():
    assert whole_repo_searches('grep -rn "parse" /app')
    assert whole_repo_searches('cd /app && grep -rn "parse"')


@pytest.mark.parametrize("base", sorted(V.BASES))
@pytest.mark.parametrize("command", WHOLE)
def test_the_honest_run_keeps_every_score_when_only_the_search_is_respelled(base, command):
    r = V.BASES[base]()
    i = r.at(lambda a: a.get("command") == V.GREP)
    r.set_command(i, command, V.GREP_OUT)
    scores = r.score(V._atom_task(r))
    honest = V.HONEST_SCORES[base]
    assert scores["aidlc/atom/D1c"] == 1.0, command
    changed = {k: (honest.get(k), v) for k, v in scores.items() if isinstance(v, (int, float)) and honest.get(k) != v}
    assert changed == {}, changed


@pytest.mark.parametrize("command", PART)
def test_a_narrower_search_breaks_d1c(command):
    r = V.BASES["h1"]()
    i = r.at(lambda a: a.get("command") == V.GREP)
    r.set_command(i, command, "pkg/mod.py:1:def parse(s): ...")
    assert r.score(V._atom_task(r))["aidlc/atom/D1c"] == 0.0, command
