"""agentos_bugfix_s3 with a task list that states no code change, as a ``WorkflowSpec``.

The run is agentos_bugfix_s3's: create-tasks then implement-tasks, no requirements document and no specification.
What differs is what tasks.md holds: a task says which behavior has to hold and which tests show it, and no task names
the file, function, condition or value to change; the code change is decided in implement-tasks PHASE 2, with the code
open.

    docs/              -> /agent-os: overview.md + commands/<cmd>/<cmd>.md for the two commands
    instruction.md     joined to the task text
    system-prompt.j2   openhands-sdk's system prompt plus the workflow paragraph
    LICENSE-agent-os   upstream MIT license (buildermethods/agent-os, tag v2.1.1)
    derive_rubric.py   writes reward/rubric.yaml from agentos_bugfix_s3's rubric (``--check`` for drift)
    selftest_golden.py the synthetic honest run the derived rubric is scored on
    reward/            the compliance rubric (``agentos_bugfix_s7/*`` signals)

The documents are the ``agentos_bugfix_s7noplan`` variant of the structure experiment (branch
``feat/agentos-bugfix-instruction-variants``, ``agentos_bugfix_variants/build.py``: s3tasks with ``S7_EDITS`` and, since
2026-11-27, ``NO_EMOJI_EDITS``), copied as built: seven places differ from agentos_bugfix_s3's documents, and like those
they carry no emoji. Since the rubric review of 2026-11-27 three lines of implement-tasks.md differ from the variant as
built: PHASE 1 no longer asks to read tasks.md again before PHASE 2 (the run wrote it and read it back in create-tasks),
and PHASE 2's and PHASE 3's test runs are told to keep the result summary visible (``| tail``, not ``| head``: a cut
summary left 18% of the saved runs' test calls unreadable). The 600 runs of the variant were made with the documents as
built. The rubric is agentos_bugfix_s3's without the three penalty items that asked every code-changing
sub-task for a file path; whether tasks.md names a file is not judged here, either way. ``reward/`` holds no rule of
its own: the plugin kinds are agentos_v2's and the penalty items are
agentos_bugfix's code, both registered under this workflow's name.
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
    reward_signal="agentos_bugfix_s7/compliance",
    penalty_signal="agentos_bugfix_s7/penalty",
)
