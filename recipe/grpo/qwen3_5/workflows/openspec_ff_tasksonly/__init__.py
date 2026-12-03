"""openspec_ff_tasksonly: a variant of openspec_ff written by ``openspec_ff_variants/build.py`` (see its docstring).

Same sandbox as openspec_ff (the ``openspec`` CLI, ``/openspec``, the forked schema, ``setup.sh``); only the documents,
the instruction and the system prompt's procedure section differ. Do not edit by hand: change build.py and rebuild.
"""

from pathlib import Path

from .. import openspec_ff as _base
from ..spec import WorkflowSpec

HERE = Path(__file__).resolve().parent


def _scorer():
    # Imported on use: a run without the workflow never loads the rubric.
    from .reward.eval import Evaluation

    return Evaluation()


SPEC = WorkflowSpec(
    docs_dir=HERE / "docs",
    container_dir="/opsx",
    entry_doc="core-workflow.md",
    instruction_file=HERE / "instruction.md",
    system_prompt={"openhands-sdk": HERE / "system-prompt.j2"},
    output_dirs=("/openspec",),
    agent_image_extra=_base.SPEC.agent_image_extra,
    sandbox_files={_base.FORK_STAGED: HERE / "sandbox" / "schemas" / _base.FORK_NAME, _base.CONFIG_STAGED: HERE / "sandbox" / "openspec-config.yaml"},
    setup_script=_base.SPEC.setup_script,
    scorers={"openhands-sdk": _scorer},
    reward_signal="openspec_ff/compliance",
    penalty_signal="openspec_ff/penalty",
)
