"""agentos_bugfix_s7 plugin kinds: agentos_v2's, one for one, under ``agentos_bugfix_s7.<name>``.

As in agentos_bugfix_s3: the rules are agentos_v2's functions (``..agentos_v2.reward.checks``) and the penalty items are
agentos_bugfix's (``..agentos_bugfix.reward.penalty``), registered here under this workflow's prefix. What this workflow's
documents ask differently -- a task list that names no file -- is not judged: the rubric leaves out the penalty items
about the named files and holds the seven about the tests.
"""

from ....workflow_rubric.checks import REGISTRY, Kind, register_shell_vars
from ...agentos_bugfix.reward import penalty as _penalty  # registers agentos_bugfix.penalty (the log_only penalty items)
from ...agentos_v2.reward import checks as _v2  # registers agentos_v2.*

for _name, _kind in list(REGISTRY.items()):
    if _name.startswith("agentos_v2.") or _name == _penalty.KIND:
        _alias = "agentos_bugfix_s7." + _name.split(".", 1)[1]
        REGISTRY.setdefault(_alias, Kind(_alias, _kind.fn, dict(_kind.params), _kind.availability, _kind.common, _kind.doc, dict(_kind.choices)))

# create-tasks.md's snippet keeps the spec folder in the same variables shape-spec.md's does (TODAY, SPEC_NAME, SPEC_PATH)
register_shell_vars("agentos_bugfix_s7", _v2.spec_folder_vars)
