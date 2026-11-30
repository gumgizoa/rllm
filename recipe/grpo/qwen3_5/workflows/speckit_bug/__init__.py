"""Spec Kit bug workflow: assess -> fix -> test (GitHub Spec Kit's ``bug`` extension), as a ``WorkflowSpec``.

    docs/              -> /speckit: bugfix-workflow.md, stages/01-assess.md 02-fix.md 03-test.md
    build.py           regenerates docs/stages/ from spec-kit's extensions/bug/commands/ and names
                       every edit to the upstream text (``--list``; ``--check`` for drift)
    instruction.md     the pointer joined to the task text ("Follow the workflow defined in
                       /speckit/bugfix-workflow.md ...")
    system-prompt.j2   openhands-sdk's system prompt with its procedure section rewritten
    LICENSE-spec-kit   upstream MIT license (spec-kit 0443760542e7, bug extension 1.0.1)

Spec Kit runs one command per turn with a person in between; here one session runs all of it, so
``bugfix-workflow.md`` (hand-written, no upstream counterpart) strings the stages together. Reports go
to ``/tmp/speckit/bugs/issue/`` -- outside the repository, so neither the diff nor the agent's
``git clean`` reaches them -- with the slug fixed to ``issue``. A failed or partial test loops back
to fix, at most three rounds (``fix.md``/``test.md``, ``fix-2.md``/``test-2.md``, ``fix-3.md``/
``test-3.md``). The documents, the instruction and the system prompt name each other by absolute
path, so they are versioned together. ``reward/`` holds the generated compliance rubric (``speckit_bug/*``
signals); until ``reward/rubric.yaml`` exists the workflow has no scorer and reports resolve rate only.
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
    container_dir="/speckit",
    entry_doc="bugfix-workflow.md",
    instruction_file=HERE / "instruction.md",
    system_prompt={"openhands-sdk": HERE / "system-prompt.j2"},
    output_dirs=("/tmp/speckit",),
    scorers={"openhands-sdk": _scorer} if (HERE / "reward" / "rubric.yaml").is_file() else {},
    reward_signal="speckit_bug/compliance",
    penalty_signal="speckit_bug/penalty",
)
