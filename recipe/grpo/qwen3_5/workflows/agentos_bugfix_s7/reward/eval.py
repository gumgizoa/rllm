"""agentos_bugfix_s7 compliance: ``rubric.yaml`` interpreted by the common rubric engine.

The rubric is agentos_bugfix_s3's without the items about the files tasks.md names (``../derive_rubric.py``);
the ``agentos_bugfix_s7/*`` signals come from it (``agentos_bugfix_s7/compliance`` is the reward signal). Its plugin kinds
are agentos_v2's, registered under ``agentos_bugfix_s7.*`` in ``checks.py``.

The rubric also holds seven ``log_only`` penalty items (kind ``agentos_bugfix_s7.penalty``), about the test behaviour of
implement-tasks. Their code is agentos_bugfix's
(``..agentos_bugfix.reward.penalty``, ``penalty_tests``), used as it is. They are not part of ``compliance``;
``penalty.post`` reports their mean as ``agentos_bugfix_s7/penalty``, by the rule every workflow shares. No item is
judged against the task's reference fix here, so ``agentos_bugfix_s7/penalty_solved`` equals ``agentos_bugfix_s7/penalty``.
"""

from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric.evaluation import RubricEvaluation

from ...agentos_bugfix.reward import penalty


class Evaluation(RubricEvaluation):
    def __init__(self):
        super().__init__(Path(__file__).with_name("rubric.yaml"), prefix="agentos_bugfix_s7", plugins=[f"{__package__}.checks"], inputs=penalty.inputs, post=penalty.post)
