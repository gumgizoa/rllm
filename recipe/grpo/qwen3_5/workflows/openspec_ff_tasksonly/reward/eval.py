"""openspec_ff_tasksonly compliance: the variant's own ``rubric.yaml`` (written by
``openspec_ff_variants/tasksonly_rubric.py``; do not edit by hand), scored by the common rubric engine with
openspec_ff's check kinds. One signal enters the reward, ``openspec_ff/compliance`` = 0.3 * ``group.artifact`` +
0.3 * ``group.accuracy`` + 0.4 * ``group.action``; there is no separate penalty score (the ``*.penalty.*`` items are
scored inside their groups).
"""

from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric.evaluation import RubricEvaluation
from recipe.grpo.qwen3_5.workflows.openspec_ff.reward import checks, penalty


class Evaluation(RubricEvaluation):
    def __init__(self):
        super().__init__(Path(__file__).with_name("rubric.yaml"), prefix="openspec_ff", plugins=[checks.__name__, penalty.__name__])
        for item in self.rubric.items:  # an all_of entry the registry would reject fails here, not on every rollout
            if item.check.kind == "openspec_ff.all_of":
                checks.sub_items(item)
