"""Task sets of the hidden-atom pipeline: where each task's spec, test patch and graded tests come from.

- swebench_pro_feat: the SWE-bench Pro V2 feature subset (datasets/swebench_pro_feat/subset-ids-feat.txt), rLLM
  dataset swebenchpro_v2_feat/test (../swebench-pro-v2/prepare_swebenchpro_v2.py). Spec = the task description,
  test patch and fail/pass-to-pass lists from the prepared task directory.
- swe_feature_384: the swe-feature training set (s3 <dataset source>,
  local copy AIDLC_384_DATASET), rLLM dataset swe_feature_384/train (``register``). feat-py / feat-go: spec = the
  <task_description> block, test patch = the diff heredocs of tests/eval.sh, graded tests from tests/instance.json.
  bugfix: spec = the issue (instruction.md), test patch tests/test.patch, graded test files from tests/config.json;
  bug fixes get atoms for the simulator but no hidden atom (trained as C2).

A task id is the last part of the rLLM task name, the id the harness uses for the atom directory.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import tomllib
from aidlc_exp.common import DATA_DIR, OUT_DIR, SUBSET_IDS, dataset_dir, load_tasks, read_ids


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
    name: str
    rllm_dataset: str
    rllm_split: str

    @property
    def data_dir(self) -> Path:  # final atoms (committed)
        return DATA_DIR / self.name

    @property
    def work_dir(self) -> Path:  # labels, probe rounds, state (git-ignored)
        return OUT_DIR / "atoms" / self.name

    @property
    def probe_runs_dir(self) -> Path:  # probe rollouts (git-ignored)
        return OUT_DIR / "probe-runs" / self.name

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


def _task_description(instruction: str) -> str:
    m = re.search(r"<task_description>\s*(.*?)\s*</task_description>", instruction, re.S)
    if not m:
        raise ValueError("instruction has no <task_description> block")
    return m.group(1).strip() + "\n"


def _eval_test_patch(eval_sh: str) -> str:
    """The <<'EOF_x' heredocs of tests/eval.sh whose body is a diff (git apply - <<'EOF_x', or cat > file first)."""
    bodies = [m.group(2) for m in re.finditer(r"<<\s*'?(EOF_\w+)'?[^\n]*\n(.*?)\n\1\n", eval_sh, re.S)]
    parts = [b for b in bodies if b.lstrip().startswith("diff --git")]
    if not parts:
        raise ValueError("tests/eval.sh has no heredoc with the test patch")
    return "\n".join(parts) + "\n"


class SweFeature384(TaskSet):
    name, rllm_dataset, rllm_split = "swe_feature_384", "swe_feature_384", "train"

    @property
    def source(self) -> Path:
        """Local copy of the dataset (task_ids.txt and feat-py/, feat-go/, bugfix/ task directories)."""
        if not os.environ.get("AIDLC_384_DATASET"):
            raise SystemExit("AIDLC_384_DATASET is not set (the local copy of the swe-feature 384 dataset)")
        return Path(os.environ["AIDLC_384_DATASET"])

    def rows(self) -> list[dict]:
        """Every task directory: split (feat-py, feat-go, bugfix), rLLM task name, task id."""
        rows = []
        for line in (self.source / "task_ids.txt").read_text().splitlines():
            split, tdir = line.split()
            d = self.source / split / tdir
            name = tomllib.loads((d / "task.toml").read_text())["task"]["name"]
            rows.append({"split": split, "name": name, "id": name.rsplit("/", 1)[-1], "dir": d})
        if len({r["id"] for r in rows}) != len(rows):
            raise SystemExit("task ids are not unique")
        return rows

    def tasks(self) -> list[AtomTask]:
        out = []
        for r in self.rows():
            d, instruction = r["dir"], (r["dir"] / "instruction.md").read_text(encoding="utf-8")
            if r["split"] == "bugfix":
                cfg = json.loads((d / "tests" / "config.json").read_text())
                out.append(
                    AtomTask(
                        id=r["id"],
                        kind="bugfix",
                        spec=instruction.strip() + "\n",
                        instruction=instruction,
                        test_patch=(d / "tests" / "test.patch").read_text(encoding="utf-8", errors="replace"),
                        test_files=parse_list(cfg.get("test_files")),
                    )
                )
            else:
                inst = json.loads((d / "tests" / "instance.json").read_text())
                out.append(
                    AtomTask(
                        id=r["id"],
                        kind="feature",
                        spec=_task_description(instruction),
                        instruction=instruction,
                        test_patch=_eval_test_patch((d / "tests" / "eval.sh").read_text(encoding="utf-8", errors="replace")),
                        f2p=parse_list(inst.get("FAIL_TO_PASS")),
                        p2p=parse_list(inst.get("PASS_TO_PASS")),
                    )
                )
        return out

    def index(self) -> dict[str, int]:
        return json.loads((self.data_dir / "dataset-index.json").read_text())

    @staticmethod
    def _row(r: dict) -> dict:
        inst = (r["dir"] / "instruction.md").read_text(encoding="utf-8")
        return {"id": r["name"], "task_id": r["name"], "task_path": str(r["dir"]), "instruction": inst, "question": inst, "data_source": r["split"]}

    def register(self) -> None:
        """Register the rLLM dataset (row id = [task].name, so rLLM resolves the restored images rllm-task-<name>)
        and write data/swe_feature_384/dataset-index.json."""
        from rllm.data.dataset import DatasetRegistry

        rows = sorted(self.rows(), key=lambda r: r["name"])
        DatasetRegistry.register_dataset(
            name=self.rllm_dataset,
            data=[self._row(r) for r in rows],
            split=self.rllm_split,
            source=f"<dataset source> ({self.source})",
            description="SWE training set (384: feat-py 162, feat-go 109, bugfix 113) for AI-DLC GRPO; images restored from the S3 registry",
            category="agentic",
        )
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "dataset-index.json").write_text(json.dumps({r["id"]: i for i, r in enumerate(rows)}, indent=1), encoding="utf-8")
        print(f"registered {self.rllm_dataset}/{self.rllm_split}: {len(rows)} tasks")


SETS: dict[str, TaskSet] = {s.name: s for s in (SwebenchProFeat(), SweFeature384())}
