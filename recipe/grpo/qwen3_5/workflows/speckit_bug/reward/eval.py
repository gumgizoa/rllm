"""speckit_bug compliance: ``rubric.yaml`` (written by ``build_rubric.py`` for the E6d documents) interpreted by the
common rubric engine.

The items are one plugin kind, ``speckit_bug.e6d`` (``e6d.py``: one rule per item); ``checks.py`` keeps the kinds
and helpers it builds on (the reference-fix lookup, the related-test run, the check scripts' exit status). The
``inputs`` hook gives the checks the issue text, the task's gold source files and the run's patch; the ``post`` hook
is the common one (``workflow_rubric/penalty.py``): it folds the log-only ``*.penalty.*`` items into
``speckit_bug/penalty`` (never part of ``speckit_bug/compliance``).
"""

from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric.evaluation import RubricEvaluation

from . import checks, e6d  # noqa: F401 -- ``checks`` registers the kinds ``e6d`` and the penalty items use


class Evaluation(RubricEvaluation):
    def __init__(self):
        super().__init__(Path(__file__).with_name("rubric.yaml"), prefix="speckit_bug", plugins=[f"{__package__}.checks", f"{__package__}.e6d"], inputs=e6d.inputs, post=e6d.post)
