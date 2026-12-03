"""openspec_ff_tasksonly compliance: the variant's own ``rubric.yaml`` (written by
``openspec_ff_variants/tasksonly_rubric.py``; do not edit by hand), scored by the common rubric engine with
openspec_ff's check kinds and penalty. The signals keep openspec_ff's names (``openspec_ff/compliance``,
``openspec_ff/penalty``), so a run of this variant is read as any openspec_ff run is.
"""

from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric.evaluation import RubricEvaluation
from recipe.grpo.qwen3_5.workflows.openspec_ff.reward import checks, penalty


class Evaluation(RubricEvaluation):
    def __init__(self):
        super().__init__(Path(__file__).with_name("rubric.yaml"), prefix="openspec_ff", plugins=[checks.__name__], post=penalty.post)
        for item in self.rubric.items:  # an all_of entry the registry would reject fails here, not on every rollout
            if item.check.kind == "openspec_ff.all_of":
                checks.sub_items(item)
