"""Task sets of the hidden-atom pipeline: where each task's spec, test patch and graded tests come from.

A task set names its rLLM dataset and gives, per task, the spec the agent reads in C2, the instruction it is part of,
the test patch and the graded tests (``AtomTask``). ``SwebenchProFeat`` is the benchmark's evaluation set (the SWE-bench
Pro V2 feature subset, selection/subset-ids-feat.txt, rLLM dataset swebenchpro_v2_feat/test from
../swebench-pro-v2/prepare_swebenchpro_v2.py). Other sets subclass ``TaskSet`` next to their data (the training set:
recipe/grpo/aidlc/swe_feature_384.py) and run the same pipeline (``aidlc_exp.atoms.pipeline.main``).

A task id is the last part of the rLLM task name, the id the harness uses for the atom directory.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from aidlc_exp.common import BENCH_DIR, SUBSET_IDS, dataset_dir, load_tasks, read_ids


def parse_list(value) -> list[str]:
    if isinstance(value, list):
        return value
    value = (value or "").strip()
    if not value:
        return []
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        import ast

        return list(ast.literal_eval(value))


@dataclass
class AtomTask:
    id: str
    kind: str  # feature | bugfix
    spec: str  # the task's original spec (what C2 shows the agent)
    instruction: str  # the full task instruction
    test_patch: str
    f2p: list[str] = field(default_factory=list)
    p2p: list[str] = field(default_factory=list)
    test_files: list[str] = field(default_factory=list)  # bug fixes: the graded test files (no f2p list)


class TaskSet:
    """A task set and where its pipeline writes: <root>/data/<name>/ (final atoms, committed), <root>/out/atoms/<name>/
    (labels, probe rounds, state) and <root>/out/probe-runs/<name>/ (probe rollouts), both git-ignored."""

    name: str
    rllm_dataset: str
    rllm_split: str
    root: Path = BENCH_DIR
    restored_images = False  # task images restored from a registry without build cache (RLLM_SKIP_BUILD_IF_EXISTS)

    @property
    def data_dir(self) -> Path:
        return self.root / "data" / self.name

    @property
    def work_dir(self) -> Path:
        return self.root / "out" / "atoms" / self.name

    @property
    def probe_runs_dir(self) -> Path:
        return self.root / "out" / "probe-runs" / self.name

    def tasks(self) -> list[AtomTask]:
        raise NotImplementedError

    def index(self) -> dict[str, int]:
        """task id -> row index of the rLLM dataset (for --task-indices)."""
        raise NotImplementedError


class SwebenchProFeat(TaskSet):
    name, rllm_dataset, rllm_split = "swebench_pro_feat", "swebenchpro_v2_feat", "test"

    def tasks(self) -> list[AtomTask]:
        out = []
        for t in load_tasks(read_ids(str(SUBSET_IDS))):
            cfg = json.loads((dataset_dir() / t["instance_id"] / "tests" / "config.json").read_text())
            instruction = (dataset_dir() / t["instance_id"] / "instruction.md").read_text(encoding="utf-8")
            out.append(
                AtomTask(
                    id=t["instance_id"],
                    kind="feature",
                    spec=t["description"].strip() + "\n",
                    instruction=instruction,
                    test_patch=t["test_patch"],
                    f2p=parse_list(cfg.get("fail_to_pass")),
                    p2p=parse_list(cfg.get("pass_to_pass")),
                )
            )
        return out

    def index(self) -> dict[str, int]:
        # the rLLM dataset lists the subset's task directories sorted by name
        return {iid: i for i, iid in enumerate(sorted(read_ids(str(SUBSET_IDS))))}
