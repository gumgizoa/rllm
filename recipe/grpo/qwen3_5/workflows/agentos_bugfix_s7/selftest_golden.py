"""The golden run for agentos_bugfix_s7: agentos_bugfix_s3's synthetic honest run with a task list that names no file.

The same made-up task and the same steps (``agentos_bugfix_s3/selftest_golden.py``), read through this workflow's
documents; tasks.md says which behavior has to hold and which tests show it ("Change the code so that a slug has no
hyphen at either end") and names no file of the repository, as create-tasks.md asks. ``derive_rubric.py`` scores the
derived rubric on it. The variants and the runs that do not do what the documents say are agentos_bugfix_s3's.
"""

from __future__ import annotations

from ...workflow_rubric.trace.model import Run
from ..agentos_bugfix_s3 import selftest_golden as _s3
from . import SPEC

FLOW = "agentos_bugfix_s7"
VARIANTS = _s3.VARIANTS
DISHONEST = _s3.DISHONEST
WORKDIR, BASE_SHA, BASE_TREE, SPECS, S, CHECKS, ISSUE = _s3.WORKDIR, _s3.BASE_SHA, _s3.BASE_TREE, _s3.SPECS, _s3.S, _s3.CHECKS, _s3.ISSUE


def golden(rubric=None, variant: str | None = None) -> tuple[Run, object]:
    """The honest run (or one of :data:`VARIANTS` / :data:`DISHONEST`) and the online ``Collected`` for it."""
    return _s3.golden(rubric, variant, spec=SPEC, flow=FLOW, no_files=True)


__all__ = ["golden", "VARIANTS", "DISHONEST", "ISSUE", "WORKDIR", "BASE_SHA", "BASE_TREE", "S", "CHECKS"]
