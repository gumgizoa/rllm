"""agentos_bugfix_s3 compliance: ``rubric.yaml`` interpreted by the common rubric engine.

The rubric is agentos_bugfix's with the items of the two planning commands removed (``../derive_rubric.py``); the
``agentos_bugfix_s3/*`` signals come from it (``agentos_bugfix_s3/compliance`` is the reward signal). Its plugin kinds are
agentos_v2's, registered under ``agentos_bugfix_s3.*`` in ``checks.py``.

The rubric also holds ten ``log_only`` penalty items (kind ``agentos_bugfix_s3.penalty``): three about the files tasks.md
names (two against the final change, one against the task's reference fix that only an unsolved rollout is paid by:
``agentos_bugfix_s3/penalty_solved``) and seven about the test behaviour of implement-tasks. Their code is agentos_bugfix's
(``..agentos_bugfix.reward.penalty``, ``penalty_tests``), used as it is. They are not part of ``compliance``;
``penalty.post`` reports their mean as ``agentos_bugfix_s3/penalty``, by the rule every workflow shares.
"""

from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric.evaluation import RubricEvaluation

from ...agentos_bugfix.reward import penalty


class Evaluation(RubricEvaluation):
    def __init__(self):
        super().__init__(Path(__file__).with_name("rubric.yaml"), prefix="agentos_bugfix_s3", plugins=[f"{__package__}.checks"], inputs=penalty.inputs, post=penalty.post)
