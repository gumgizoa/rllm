#!/usr/bin/env python3
"""Split the feature subset into iteration batches (sampled iterations before the final full run).

    python3 recipe/eval/swebench-pro-v2/aidlc/plan_iterations.py [--sizes 6,6,8,8,12,16,24,...]

Each iteration runs C1, C2 and C6-L2 on a batch of tasks no earlier iteration has used; the setup
(workflow rules, simulator, Gate Router) is fixed between iterations when the results show a problem.
Once every task has been in some iteration, the frozen setup runs once more on all tasks (final run).

Batches are stratified by repository: tasks are ordered round-robin over repositories (each repository's
tasks shuffled with a fixed seed), so every batch spreads over repositories. Writes
``out/iterations/plan.json`` (task indices of ``swebenchpro_v2_feat`` per iteration). Iterations 1 and 2
were picked by hand before this plan existed and keep their tasks.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = Path("/data/MMI/eungizoa/rllm-home/datasets/swebenchpro_v2_feat")
DONE = {"iter1": [14, 104, 31, 124, 67, 51], "iter2": [73, 107, 2, 125, 92, 68]}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--sizes", default="6,8,8,12,16,24,32", help="batch sizes after iter2; the last size repeats")
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    ids = sorted(d.name for d in DATASET.iterdir() if d.name.startswith("instance_"))
    used = {i for v in DONE.values() for i in v}
    by_repo: dict[str, list[int]] = defaultdict(list)
    for i, iid in enumerate(ids):
        if i not in used:
            by_repo[iid.split("__")[0].removeprefix("instance_")].append(i)
    rng = random.Random(a.seed)
    for v in by_repo.values():
        rng.shuffle(v)
    order = []
    repos = sorted(by_repo, key=lambda r: -len(by_repo[r]))
    while any(by_repo.values()):
        for r in repos:
            if by_repo[r]:
                order.append(by_repo[r].pop())
    sizes = [int(x) for x in a.sizes.split(",")]
    plan = dict(DONE)
    k, n = 3, 0
    while n < len(order):
        size = sizes[min(k - 3, len(sizes) - 1)]
        plan[f"iter{k}"] = order[n : n + size]
        n += size
        k += 1
    out = HERE / "out" / "iterations" / "plan.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"tasks": ids, "plan": plan}, indent=1), encoding="utf-8")
    for name, idx in plan.items():
        repos_in = sorted({ids[i].split("__")[0].removeprefix("instance_") for i in idx})
        print(f"{name}: {len(idx)} tasks, repos {repos_in}")
    print(f"total {sum(len(v) for v in plan.values())} of {len(ids)}")


if __name__ == "__main__":
    main()
