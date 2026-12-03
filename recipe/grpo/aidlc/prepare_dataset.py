#!/usr/bin/env python3
"""Hidden atoms for an AI-DLC training set: any registered rLLM dataset of harbor SWE tasks, SWE-bench Pro V2 as the
example.

    python recipe/grpo/aidlc/prepare_dataset.py --dataset <name> [--split train] <pipeline command> [options]

The dataset is one registered with task_path rows (rllm.data.dataset.DatasetRegistry), every task a harbor task
directory: instruction.md, task.toml, environment/Dockerfile, tests/. Per task this reads

    spec         the <pr_description> or <task_description> block of instruction.md (or the whole instruction)
    test patch   tests/test_patch.patch (or --test-patch, a path under the task directory)
    graded tests tests/config.json fail_to_pass / pass_to_pass

and runs the hidden-atom pipeline (aidlc_exp.atoms.pipeline) on it. Final atoms go to recipe/grpo/aidlc/data/<name>/
(recipe.aidlc.atoms_dir for training), working state and probe rollouts to $RLLM_HOME/aidlc/. Training uses the
whole registered dataset, so register exactly the tasks to train on (a subset as its own dataset) before this.

Example, SWE-bench Pro V2 (recipe/eval/swebench-pro-v2): register the training tasks as a subset, leaving out the
AI-DLC evaluation set (recipe/eval/aidlc/selection/subset-ids-feat.txt), then

    python recipe/eval/swebench-pro-v2/prepare_swebenchpro_v2.py --ids train-ids.txt --name swebenchpro_v2_train
    python recipe/grpo/aidlc/prepare_dataset.py --dataset swebenchpro_v2_train --split test all

Needs RLLM_HOME, ANTHROPIC_API_KEY (recipe/eval/aidlc/.env), the task images and, for the probe, the LiteLLM proxy
on :18100 (README "hidden atom 생성").
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from aidlc_exp.atoms import pipeline
from aidlc_exp.atoms.tasks import AtomTask, TaskSet, parse_list

SPEC_RE = re.compile(r"<(pr_description|task_description)>\s*(.*?)\s*</\1>", re.S)


def task_spec(instruction: str) -> str:
    """The spec block of a harbor instruction, or the whole instruction when it has none (an issue)."""
    m = SPEC_RE.search(instruction)
    return (m.group(2) if m else instruction).strip() + "\n"


def task_id(row: dict) -> str:
    """The id the harness uses: the task directory name for SWE-bench Pro, the last part of the rLLM task name else."""
    name = Path(row["task_path"]).name
    return name if name.startswith("instance_") else str(row["id"]).rsplit("/", 1)[-1]


class HarborTaskSet(TaskSet):
    """A registered rLLM dataset of harbor SWE tasks."""

    root = Path(__file__).resolve().parent

    def __init__(self, dataset: str, split: str, name: str | None = None, kind: str = "feature", test_patch: str = "tests/test_patch.patch", restored_images: bool = False):
        self.rllm_dataset, self.rllm_split, self.name = dataset, split, name or dataset
        self.kind, self.test_patch, self.restored_images = kind, test_patch, restored_images

    def rows(self) -> list[dict]:
        from rllm.data.dataset import DatasetRegistry

        ds = DatasetRegistry.load_dataset(self.rllm_dataset, self.rllm_split)
        if ds is None:
            raise SystemExit(f"dataset {self.rllm_dataset}/{self.rllm_split} is not registered")
        rows = ds.get_data()
        if any("task_path" not in r for r in rows):
            raise SystemExit(f"{self.rllm_dataset}: rows need task_path (a harbor task directory)")
        return rows

    def tasks(self) -> list[AtomTask]:
        out = []
        for row in self.rows():
            d = Path(row["task_path"])
            instruction = (d / "instruction.md").read_text(encoding="utf-8")
            cfg = json.loads((d / "tests" / "config.json").read_text()) if (d / "tests" / "config.json").is_file() else {}
            patch = d / self.test_patch
            out.append(
                AtomTask(
                    id=task_id(row),
                    kind=self.kind,
                    spec=task_spec(instruction),
                    instruction=instruction,
                    test_patch=patch.read_text(encoding="utf-8", errors="replace") if patch.is_file() else "",
                    f2p=parse_list(cfg.get("fail_to_pass")),
                    p2p=parse_list(cfg.get("pass_to_pass")),
                    test_files=parse_list(cfg.get("test_files")),
                )
            )
        return out

    def index(self) -> dict[str, int]:
        return {task_id(row): i for i, row in enumerate(self.rows())}


def main() -> None:
    p = pipeline.parser(__doc__)
    p.add_argument("--dataset", required=True, help="registered rLLM dataset of harbor SWE tasks")
    p.add_argument("--split", default="train")
    p.add_argument("--name", help="atom set name, data/<name>/ (default: the dataset name)")
    p.add_argument("--kind", choices=["feature", "bugfix"], default="feature", help="bugfix: issue-style specs, atoms for the simulator only (C2)")
    p.add_argument("--test-patch", default="tests/test_patch.patch", help="test patch path under each task directory")
    p.add_argument("--restored-images", action="store_true", help="task images restored without build cache (RLLM_SKIP_BUILD_IF_EXISTS=1)")
    a = p.parse_args()
    ts = HarborTaskSet(a.dataset, a.split, a.name, a.kind, a.test_patch, a.restored_images)
    sys.exit(1 if pipeline.run(ts, a) else 0)


if __name__ == "__main__":
    main()
