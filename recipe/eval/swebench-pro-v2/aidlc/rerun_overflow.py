#!/usr/bin/env python3
"""Re-run, with preserve_thinking: false, the AI-DLC rollouts of the iterations that exceeded the context.

    python3 recipe/eval/swebench-pro-v2/aidlc/rerun_overflow.py [--run-name overflow-rerun] [--launch]

Decision (2026-11-14): the iterations keep the model's default chat template (past reasoning preserved,
overflow = failure). After every iteration is done, each C2 / C6-L2 rollout of iter2 and later that ended in
``context_exceeded`` is run again on the same task and condition with
``config/qwen3_8-flash-next-nopreserve.yaml`` (the template drops reasoning before the last user message).
C1 is not re-run: it has a single user message, so the setting would not change its prompts.

Without ``--launch`` it prints the cases. With ``--launch`` it starts one rLLM eval per condition (task
indices of ``swebenchpro_v2_feat``) under ``out/runs/<run-name>/``, concurrency 4 + 4 (shared servers: total 8).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
RUNS = HERE / "out" / "runs"
SAMPLING = "recipe/eval/swebench-pro-v2/aidlc/config/qwen3_8-flash-next-nopreserve.yaml"
LABELS = {"c2": "c2", "c6-L2": "c6"}


def overflow_cases() -> dict[str, list[tuple[str, str]]]:
    """label -> [(iteration, instance_id)] of rollouts that ended in context_exceeded (iter2 and later)."""
    cases: dict[str, list[tuple[str, str]]] = {lab: [] for lab in LABELS}
    for run in sorted(RUNS.iterdir(), key=lambda p: p.name):
        m = re.fullmatch(r"iter(\d+)[a-z]?", run.name)  # verification batches (iter10b, ...) included
        if not m or int(m.group(1)) < 2:
            continue  # iteration 1 used the old setup (128K + condenser)
        for lab in LABELS:
            for s in sorted((run / lab).glob("*/attempt*/summary.json")):
                if json.loads(s.read_text()).get("termination") == "context_exceeded":
                    cases[lab].append((run.name, s.parent.parent.name))
    return cases


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--run-name", default="overflow-rerun")
    p.add_argument("--launch", action="store_true")
    p.add_argument("--concurrency", type=int, default=4)
    a = p.parse_args()
    tasks = json.loads((HERE / "out" / "iterations" / "plan.json").read_text())["tasks"]
    cases = overflow_cases()
    for lab, rows in cases.items():
        print(f"{lab}: {len(rows)} overflowed rollouts")
        for it, iid in rows:
            print(f"  {it:7} {tasks.index(iid):4} {iid}")
    if not a.launch:
        return
    out = RUNS / a.run_name
    out.mkdir(parents=True, exist_ok=True)
    (out / "cases.json").write_text(json.dumps(cases, indent=1), encoding="utf-8")
    for lab, rows in cases.items():
        if not rows:
            continue
        # one re-run per task: a task that overflowed in several iterations (verification batches re-run
        # tasks) is launched once, since rLLM result directories are keyed by instance id
        uniq = sorted({tasks.index(iid) for _, iid in rows})
        idx = ",".join(map(str, uniq))
        env = dict(os.environ, AIDLC_LABEL=lab, AIDLC_SAMPLING=SAMPLING)
        with open(out / f"{lab}.log", "w") as log:
            proc = subprocess.Popen(
                [str(HERE / "run_condition.sh"), LABELS[lab], str(min(a.concurrency, len(uniq))), a.run_name, "--task-indices", idx],
                cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
            )
        print(f"started {lab} (pid {proc.pid}, tasks {idx})")
        time.sleep(5)  # rLLM result directories are named by the launch second


if __name__ == "__main__":
    main()
