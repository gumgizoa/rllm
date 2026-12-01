"""agentos_bugfix_s3 plugin kinds: agentos_v2's, one for one, under ``agentos_bugfix_s3.<name>``.

The workflows share the spec folder, tasks.md's shape, the check scripts and PHASE 3, so the rules are the same
functions (``..agentos_v2.reward.checks``); only the names differ, because a rubric's plugin kinds carry its workflow's
prefix. What differs between the documents is passed as a parameter (``report``'s ``suite_section``).

The penalty items are agentos_bugfix's (``..agentos_bugfix.reward.penalty`` and its ``penalty_tests``), the same
functions under ``agentos_bugfix_s3.penalty``: that module is the one place the penalty rules of agentos_bugfix and the
workflows derived from it are written. Nothing else is taken from the agentos_bugfix package.
"""

from ....workflow_rubric.checks import REGISTRY, Kind, register_shell_vars
from ...agentos_bugfix.reward import penalty as _penalty  # registers agentos_bugfix.penalty (the log_only penalty items)
from ...agentos_v2.reward import checks as _v2  # registers agentos_v2.*

for _name, _kind in list(REGISTRY.items()):
    if _name.startswith("agentos_v2.") or _name == _penalty.KIND:
        _alias = "agentos_bugfix_s3." + _name.split(".", 1)[1]
        REGISTRY.setdefault(_alias, Kind(_alias, _kind.fn, dict(_kind.params), _kind.availability, _kind.common, _kind.doc, dict(_kind.choices)))

# create-tasks.md's snippet keeps the spec folder in the same variables shape-spec.md's does (TODAY, SPEC_NAME, SPEC_PATH)
register_shell_vars("agentos_bugfix_s3", _v2.spec_folder_vars)
