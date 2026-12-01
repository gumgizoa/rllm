"""agentos_bugfix without its two planning commands (shape-spec, write-spec), as a ``WorkflowSpec``.

The run is create-tasks then implement-tasks: no requirements document and no specification are written, the
task description and the repository take their place, and create-tasks makes the spec folder itself. The
system prompt keeps openhands-sdk's own procedure section and adds a paragraph pointing at the workflow.

    docs/              -> /agent-os: overview.md + commands/<cmd>/<cmd>.md for the two commands
    instruction.md     joined to the task text
    system-prompt.j2   openhands-sdk's system prompt plus the workflow paragraph
    LICENSE-agent-os   upstream MIT license (buildermethods/agent-os, tag v2.1.1)
    derive_rubric.py   writes reward/rubric.yaml from agentos_bugfix's rubric (``--check`` for drift)
    selftest_golden.py the synthetic honest run the derived rubric is scored on
    reward/            the compliance rubric and its code (``agentos_bugfix_s3/*`` signals)

The documents are the ``agentos_bugfix_s3tasks`` variant of the structure experiment (branch
``feat/agentos-bugfix-instruction-variants`` at 4f762dc6, ``agentos_bugfix_variants/build.py``), copied as built, and
then, with agentos_bugfix's documents (its T12, 2026-11-26), without emoji: the report's Status values are their words
alone and a task left failing or found not done is marked ``- [!]`` (nine lines of implement-tasks.md). Since
2026-12-01 three more lines of implement-tasks.md differ from the variant as built, as in agentos_bugfix and
agentos_bugfix_s7 (the rubric review of 2026-11-27): PHASE 1 no longer asks to read tasks.md again before PHASE 2, and
PHASE 2's and PHASE 3's test runs are told to keep the result summary visible (``| tail``, not ``| head``). Spec
files go to ``/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`` as in agentos_bugfix. The rubric is agentos_bugfix's
without the items of the two planning commands. ``reward/`` holds no rule of its own: the plugin kinds are
agentos_v2's and the penalty items are agentos_bugfix's code (``agentos_bugfix/reward/penalty.py``), both registered
under this workflow's name, so the signals carry it and its curves stay apart from agentos_bugfix's. Until ``reward/rubric.yaml``
exists the workflow has no scorer and reports resolve rate only.
"""

from __future__ import annotations

from pathlib import Path

from ..spec import WorkflowSpec

HERE = Path(__file__).resolve().parent


def _scorer():
    # Imported on use: a run without the workflow never loads the rubric.
    from .reward.eval import Evaluation

    return Evaluation()


SPEC = WorkflowSpec(
    docs_dir=HERE / "docs",
    container_dir="/agent-os",
    entry_doc="overview.md",
    instruction_file=HERE / "instruction.md",
    system_prompt={"openhands-sdk": HERE / "system-prompt.j2"},
    output_dirs=("/tmp/agent-os",),
    scorers={"openhands-sdk": _scorer} if (HERE / "reward" / "rubric.yaml").is_file() else {},
    reward_signal="agentos_bugfix_s3/compliance",
    penalty_signal="agentos_bugfix_s3/penalty",
)
