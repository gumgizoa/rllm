"""Register the 384 bugfix + feature task folders as the rLLM dataset swefeat_bugfix_384 (split test).

    RLLM_HOME=<rllm home> python register.py <task root> <images.tsv to write>

Row id = task folder name, so the image rLLM looks for is rllm-task-<folder name, lower case>.
images.tsv: <split> <id> <rllm tag> <docker_image in task.toml> <environment dir>; build_images.sh reads it.
"""
import os, re, shutil, sys, tomllib
from pathlib import Path

from rllm.data import DatasetRegistry

NAME = "swefeat_bugfix_384"
src, images_tsv = Path(sys.argv[1]), Path(sys.argv[2])

listed = [line.split() for line in (src / "task_ids.txt").read_text().splitlines() if line.strip()]
rows, images, seen = [], [], set()
for split, tid in listed:
    d = src / split / tid
    assert (d / "task.toml").exists() and (d / "environment" / "Dockerfile").exists(), d
    assert tid not in seen, tid
    seen.add(tid)
    toml = tomllib.loads((d / "task.toml").read_text())
    tag = "rllm-task-" + re.sub(r"[^a-zA-Z0-9_.-]", "-", tid).lower()  # rllm.eval._resolution._build_docker_image
    images.append((split, tid, tag, toml["environment"].get("docker_image") or tag, str(d / "environment")))  # no empty field
    rows.append({"id": tid, "instruction": (d / "instruction.md").read_text(), "task_path": str(d)})
assert len(rows) == 384 and len({i[2] for i in images}) == 384, len(rows)
home = Path(os.environ["RLLM_HOME"]) / "datasets" / NAME
if home.exists():
    shutil.rmtree(home)
DatasetRegistry.register_dataset(
    name=NAME, data=rows, split="test", source=str(src), category="agentic",
    description="384 tasks: feat-py 162, feat-go 109, bugfix 113 (datasets-v2-network-flakyfix-f2pfix-rmfix-384)",
)
images_tsv.parent.mkdir(parents=True, exist_ok=True)
images_tsv.write_text("".join("\t".join(i) + "\n" for i in images))
print("registered", NAME, len(rows), {s: sum(1 for i in images if i[0] == s) for s in ("feat-py", "feat-go", "bugfix")})
