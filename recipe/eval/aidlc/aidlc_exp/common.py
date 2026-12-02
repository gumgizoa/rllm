"""Shared paths and loading of the AI-DLC benchmark (``recipe/eval/aidlc``).

Paths: ``BENCH_DIR`` is the benchmark root; ``data/`` holds the committed atom sets, ``.cache/`` downloads, ``.env``
the Claude API key. Everything a run produces goes under ``$RLLM_HOME``: rollouts to ``results_dir()``
(``eval_results/aidlc/<run>/<condition>/``, next to rLLM's episodes), the hidden-atom pipeline's working state and
probe rollouts to ``work_dir()`` (``aidlc/``).

SWE-bench Pro V2 feature subset (``selection/``):
Task text and patches come from the prepared copies in
``$RLLM_HOME/datasets/swebenchpro_v2_full/<instance_id>/`` (V2 versions: the
rewritten statement, the corrected gold and test patches). Fields the task
directories do not carry (``repo``, ``base_commit``, Scale's
``issue_specificity`` / ``issue_categories``) come from the HF dataset
``ScaleAI/SWE-bench_Pro`` (config ``default`` = the 642 V2 tasks) and are cached
in ``.cache/hf_meta.jsonl``.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BENCH_DIR.parents[2]  # the rllm repository (rllm eval runs from here)
CACHE_DIR = BENCH_DIR / ".cache"
DATA_DIR = BENCH_DIR / "data"  # committed atom sets
ATOMS_DIR = DATA_DIR / "swebench_pro_feat"  # the default atom set; a rollout's summary.json names the one it used
RULES_DIR = BENCH_DIR / "rules"  # the AI-DLC SWE rules shipped into the sandbox
SELECTION_DIR = BENCH_DIR / "selection"  # feature-subset selection scripts and outputs
SUBSET_IDS = SELECTION_DIR / "subset-ids-feat.txt"
DATASET_NAME = "swebenchpro_v2_full"

HF_ROWS_URL = "https://datasets-server.huggingface.co/rows?dataset=ScaleAI/SWE-bench_Pro&config=default&split=test&offset={offset}&length=100"
HF_FIELDS = ("instance_id", "repo", "base_commit", "repo_language", "issue_specificity", "issue_categories")

PR_DESC_RE = re.compile(r"<pr_description>\s*(.*?)\s*</pr_description>", re.S)


def dataset_dir(name: str = DATASET_NAME) -> Path:
    home = os.environ.get("RLLM_HOME")
    if not home:
        raise SystemExit("RLLM_HOME is not set (export RLLM_HOME=<rllm home directory>)")
    path = Path(home) / "datasets" / name
    if not path.is_dir():
        raise SystemExit(f"{path} does not exist; run prepare_swebenchpro_v2.py first")
    return path


def _as_list(value) -> list[str]:
    if isinstance(value, str):
        value = json.loads(value) if value.strip().startswith("[") else [value]
    return list(value or [])


def load_hf_meta(refresh: bool = False) -> dict[str, dict]:
    path = CACHE_DIR / "hf_meta.jsonl"
    if refresh or not path.is_file():
        rows: list[dict] = []
        offset = 0
        while True:
            with urllib.request.urlopen(HF_ROWS_URL.format(offset=offset), timeout=120) as resp:
                page = json.load(resp)
            batch = [r["row"] for r in page["rows"]]
            rows += [{k: r.get(k) for k in HF_FIELDS} for r in batch]
            offset += len(batch)
            if not batch or offset >= page.get("num_rows_total", offset):
                break
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            for r in rows:
                r["issue_specificity"] = _as_list(r["issue_specificity"])
                r["issue_categories"] = _as_list(r["issue_categories"])
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        tmp.replace(path)
    return {r["instance_id"]: r for r in read_jsonl(path)}


def scale_kind(specificity: list[str]) -> str:
    """Collapse Scale's multi-label ``issue_specificity`` to one coarse group, e.g. 'feat', 'bug+feat'."""
    kinds = sorted({s.rsplit("_", 1)[-1] for s in specificity})
    return "+".join(kinds) or "none"


def task_description(instruction: str) -> str:
    """The task statement inside <pr_description>, without the harness boilerplate around it."""
    m = PR_DESC_RE.search(instruction)
    return m.group(1) if m else instruction.strip()


NEW_INTERFACES_RE = re.compile(r"^#{1,4} New Interfaces\s*$(.*?)(?=^#{1,4} Requirements\s*$|\Z)", re.M | re.S)
NO_INTERFACES_RE = re.compile(r"(No new (public )?interfaces are introduced\.?\s*)+")


def new_interfaces(description: str) -> list[str]:
    """Entries of the statement's "New Interfaces" section; [] when it says there are none.

    Each entry is a block with ``Path:`` / ``Name:`` / ``Type:`` / ... lines.
    Free text that is not the "no new interfaces" sentence counts as one entry.
    """
    m = NEW_INTERFACES_RE.search(description)
    body = m.group(1).strip() if m else ""
    if not body or NO_INTERFACES_RE.fullmatch(body):
        return []
    entries = [e.strip() for e in re.split(r"(?m)^\s*-?\s*(?=(?:\*\*)?Path:)", body) if "Name:" in e]
    return entries or [body]


def load_tasks(ids: list[str] | None = None, name: str = DATASET_NAME) -> list[dict]:
    """One row per task: local V2 files joined with the HF metadata."""
    root = dataset_dir(name)
    meta = load_hf_meta()
    task_ids = sorted(p.name for p in root.iterdir() if p.name.startswith("instance_") and p.is_dir())
    if ids is not None:
        wanted = set(ids)
        task_ids = [t for t in task_ids if t in wanted]
    tasks = []
    for iid in task_ids:
        d = root / iid
        m = meta.get(iid)
        if m is None:
            raise SystemExit(f"{iid} is not in the HF metadata (refresh .cache/hf_meta.jsonl?)")
        tasks.append(
            {
                **m,
                "scale_kind": scale_kind(m["issue_specificity"]),
                "description": task_description((d / "instruction.md").read_text(encoding="utf-8")),
                "patch": (d / "solution" / "gold_patch.diff").read_text(encoding="utf-8", errors="replace"),
                "test_patch": (d / "tests" / "test_patch.patch").read_text(encoding="utf-8", errors="replace"),
            }
        )
    return tasks


def read_ids(path: str) -> list[str]:
    """One id per line; blank lines and '#' comments are ignored."""
    ids = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            ids.append(line)
    return ids


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    if path.is_file():
        with path.open(encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue  # a line cut off by an interrupted run
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)


def rollout_atoms_dir(rollout: Path) -> Path:
    """Atoms directory a rollout used (summary.json atoms_dir), the default atom set when it names none."""
    path = rollout / "summary.json"
    if path.is_file():
        value = json.loads(path.read_text()).get("atoms_dir")
        if value:
            return Path(value)
    return ATOMS_DIR


def load_env_file(path: Path = BENCH_DIR / ".env") -> None:
    """Export KEY=VALUE lines of ``path`` (the Claude API key) unless the variable is already set."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.removeprefix("export ").strip(), value.strip().strip("'\""))


def task_dir(instance_id: str) -> Path:
    """The prepared V2 task directory (``instruction.md``, ``solution/``, ``tests/``)."""
    return dataset_dir() / instance_id


def results_dir() -> Path:
    """Runs of the benchmark: ``$RLLM_HOME/eval_results/aidlc/<run>/<condition>/`` holds rLLM's ``meta.json``,
    ``results.json`` and ``episodes/`` (``rllm eval --episodes-dir``) and the harness's ``rollouts/`` (``run_dir``)."""
    from rllm import paths

    return Path(paths.eval_results_dir()) / "aidlc"


def work_dir() -> Path:
    """Working state of the hidden-atom pipeline (``atoms/<set>/``) and its probe rollouts (``probe-runs/<set>/``)."""
    from rllm import paths

    return Path(paths.rllm_home()) / "aidlc"


def condition_verdicts(cond_dir: Path) -> dict[tuple[str, int], bool]:
    """Official verdicts of one condition: (task id, attempt) -> the rLLM verifier's ``is_correct``, from the episodes
    rLLM saved in the condition directory (episode id ``<rLLM task name>:<attempt>``)."""
    out = {}
    for path in sorted((cond_dir / "episodes").glob("*.json")):
        ep = json.loads(path.read_text(encoding="utf-8"))
        name, _, attempt = str(ep.get("id", "")).rpartition(":")
        if name:
            out[(name.rsplit("/", 1)[-1], int(attempt) if attempt.isdigit() else 0)] = bool(ep.get("is_correct"))
    return out
