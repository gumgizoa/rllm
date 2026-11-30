#!/usr/bin/env python3
"""Register the bugfix training set (bugfix288) as an rLLM dataset.

The task directories are the review-261120 copy of the SWE-RL bugfix tasks
(s3://kfmai3/coding/swe-feature/review-261120/datasets-v2-network/bugfix/), as
downloaded to ``$RLLM_HOME/datasets/bugfix_q9b_signal_261120/tasks/``. The id
list (``train_tasks_bugfix288.txt``) is the 288 of those tasks that
Qwen3.5-9B solved 1-7 times in 8 (pass@8 run 20261016_swe-rl-v2-pass8-g12),
sampled for language balance and repo spread; the selection rules and the
per-task numbers are in ``bugfix_q9b_signal_261120/selection/``.

Rows follow the swe_rl_v13_* registrations: ``id`` is the bare instance id,
so the docker backend's tag ``rllm-task-<id lower-cased>`` is the name the
prebuilt images carry (s3://kfmai3/coding/swe-feature/images/, source
swe_rl_all_v13_final; set RLLM_REUSE_TASK_IMAGES=1 to use them instead of
rebuilding). The instruction is the task's own instruction.md, unwrapped: the
pass@8 counts that picked these tasks were measured with it.

``--workflow-mix a,b,c,none`` pins each task to one route (``recipe_workflow`` column, which
``workflow_for`` takes over the hash pick): tasks sorted by language, repo and id take the routes in
turn, so every route gets the same count (288 / 4 = 72), each language splits evenly across routes,
and a repo's tasks are spread over them. Register it under its own name: a pinned dataset only runs
with a harness that routes every name in it.

Usage::

    RLLM_HOME=/opt/dlami/nvme/rllm-home python recipe/grpo/qwen3_5/scripts/prepare_bugfix.py
    RLLM_HOME=/opt/dlami/nvme/rllm-home python recipe/grpo/qwen3_5/scripts/prepare_bugfix.py \
        --name bugfix288_wf4 --workflow-mix speckit_bug,openspec_ff,agentos_bugfix,none
"""

from __future__ import annotations

import argparse
import os
import sys
import tomllib
from pathlib import Path

RECIPE_DIR = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    home = os.environ.get("RLLM_HOME", "")
    ap.add_argument("--tasks-dir", type=Path, default=Path(home) / "datasets" / "bugfix_q9b_signal_261120" / "tasks")
    ap.add_argument("--ids", type=Path, default=RECIPE_DIR / "train_tasks_bugfix288.txt")
    ap.add_argument("--name", default="bugfix288")
    ap.add_argument("--split", default="train")
    ap.add_argument("--workflow-mix", default="", help="comma-separated routes to pin tasks to in turn (none = no workflow)")
    args = ap.parse_args()

    from rllm.data import DatasetRegistry

    ids = [line.strip() for line in args.ids.read_text().splitlines() if line.strip()]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"{args.ids}: duplicate ids")
    rows = []
    for iid in ids:
        d = (args.tasks_dir / iid).resolve()
        missing = [p for p in ("task.toml", "instruction.md", "environment/Dockerfile", "tests/test.sh") if not (d / p).is_file()]
        if missing:
            raise SystemExit(f"{d}: missing {missing}")
        meta = tomllib.loads((d / "task.toml").read_text())["metadata"]
        instruction = (d / "instruction.md").read_text(encoding="utf-8")
        rows.append(
            {
                "id": iid,
                "task_id": iid,
                "instruction": instruction,
                "question": instruction,
                "task_path": str(d),
                "repo": meta["repo"],
                "base_commit": meta["base_commit"],
                "language": meta["language"],
            }
        )
    mix = [w.strip() for w in args.workflow_mix.split(",") if w.strip()]
    if mix:
        sys.path.insert(0, str(RECIPE_DIR.parents[2]))  # repo root, for `recipe.` imports
        from recipe.grpo.qwen3_5.workflows import WORKFLOW_KEY, parse_workflows

        mix = list(parse_workflows(mix))
        for i, row in enumerate(sorted(rows, key=lambda r: (r["language"], r["repo"], r["id"]))):
            row[WORKFLOW_KEY] = mix[i % len(mix)]
    DatasetRegistry.register_dataset(
        name=args.name,
        data=rows,
        split=args.split,
        source=f"{args.tasks_dir} (s3://kfmai3/coding/swe-feature/review-261120/datasets-v2-network/bugfix/), ids {args.ids.name}",
        description=f"SWE-RL bugfix, Qwen3.5-9B pass@8 1-7/8, language/repo-balanced ({len(rows)})" + (f", routes pinned in turn: {'/'.join(mix)}" if mix else ""),
        category="agentic",
    )
    print(f"registered {args.name}/{args.split}: {len(rows)} tasks")


if __name__ == "__main__":
    main()
