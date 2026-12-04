"""Log one pass of the base run to wandb while it runs.  python wandb_log.py <tag> [--out DIR] [--once]

`rllm eval` writes one JSON per finished run under <out>/episodes_<tag>/ and logs nothing to wandb. This reads those
files as they appear and logs the running numbers of the pass as one wandb run (id and name `base384-<tag>`, so a
restart continues the same run):

    resolved, compliance, group.*, reward = resolved * (0.7 + 0.3 * compliance), gates_failed, engine_errors,
    item/<id> (pass rate of every rubric item and gate), termination/<reason>, split/<split>/{n,resolved,compliance}

with the number of finished runs as the step. It stops when <out>/logs/eval_<tag>.done exists (run_eval.sh writes it
after the last shard) or with --once, and then adds a table with one row per run.

env: WANDB_ENTITY (default dokpamo; the API key must be one of that entity's organization), WANDB_PROJECT (qwen3_5-swe-grpo),
     WANDB_MODE (offline to try it without the network), BASE384_ROOT, WANDB_INTERVAL (seconds between reads, 120).
A wandb failure never touches the pass: this is a separate process and run_eval.sh ignores its exit status.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import time
from collections import Counter
from pathlib import Path

PREFIX = "openspec_ff/"
FLOOR = 0.7
HERE = Path(__file__).resolve().parent


def read(path: str) -> dict | None:
    """What one finished run says; None while the file is still being written."""
    try:
        d = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    if "is_correct" not in d:  # meta.json and the like
        return {}
    task = d.get("task") or {}
    m = {k[len(PREFIX) :]: float(v) for k, v in (d.get("metrics") or {}).items() if k.startswith(PREFIX) and isinstance(v, (int, float))}
    return {"task_id": str(task.get("id") or d.get("id") or Path(path).stem), "resolved": float(bool(d.get("is_correct"))), "termination": str(d.get("termination_reason") or "unknown"),
            "steps": float((d.get("metrics") or {}).get("steps_used") or 0), "signals": m}  # fmt: skip


def splits(images_tsv: Path) -> dict[str, str]:
    """task id -> split (feat-py | feat-go | bugfix), from the images.tsv register.py wrote; empty when it is not there."""
    out = {}
    if images_tsv.is_file():
        for line in images_tsv.read_text().splitlines():
            cols = line.split("\t")
            if len(cols) > 1:
                out[cols[1]] = cols[0]
    return out


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def summary(rows: list[dict], split_of: dict[str, str]) -> dict[str, float]:
    out: dict[str, float] = {"n": float(len(rows)), "resolved": mean(r["resolved"] for r in rows), "steps": mean(r["steps"] for r in rows)}
    scored = [r for r in rows if "compliance" in r["signals"]]
    out["scored"] = float(len(scored))
    if scored:
        out["compliance"] = mean(r["signals"]["compliance"] for r in scored)
        out["compliance_resolved"] = mean(r["signals"]["compliance"] for r in scored if r["resolved"])
        out["compliance_unresolved"] = mean(r["signals"]["compliance"] for r in scored if not r["resolved"])
    out["reward"] = mean(r["resolved"] * (FLOOR + (1 - FLOOR) * r["signals"].get("compliance", 0.0)) for r in rows)
    keys = sorted({k for r in rows for k in r["signals"]} - {"compliance"})
    for k in keys:
        vals = [r["signals"][k] for r in rows if k in r["signals"]]
        # group.*, gates_failed and the diagnostics keep their names; an item's id has a stage before its first dot
        name = k if k.startswith("group.") or "." not in k else f"item/{k}"
        out[name] = mean(vals)
    for reason, n in Counter(r["termination"] for r in rows).items():
        out[f"termination/{reason}"] = n / len(rows)
    for s in sorted(set(split_of.values())):
        part = [r for r in rows if split_of.get(r["task_id"]) == s]
        if part:
            out[f"split/{s}/n"] = float(len(part))
            out[f"split/{s}/resolved"] = mean(r["resolved"] for r in part)
            out[f"split/{s}/compliance"] = mean(r["signals"].get("compliance", 0.0) for r in part)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--out", default=str(Path(os.environ.get("BASE384_ROOT", "/opt/dlami/nvme/work/base384")) / "out"))
    ap.add_argument("--images", default=None, help="images.tsv (default: <out>/../images.tsv)")
    ap.add_argument("--once", action="store_true", help="log what is there now and finish")
    ap.add_argument("--name", default=None, help="wandb run name and id (default base384-<tag>)")
    a = ap.parse_args()
    out = Path(a.out)
    split_of = splits(Path(a.images) if a.images else out.parent / "images.tsv")
    done_mark = out / "logs" / f"eval_{a.tag}.done"
    interval = float(os.environ.get("WANDB_INTERVAL", "120"))

    import wandb

    name = a.name or f"base384-{a.tag}"
    run = wandb.init(entity=os.environ.get("WANDB_ENTITY", "dokpamo"), project=os.environ.get("WANDB_PROJECT", "qwen3_5-swe-grpo"), id=name, name=name, resume="allow",
                     group="base384", job_type="eval", config={"tag": a.tag, "workflow": "openspec_ff_tasksonly", "model": "Qwen3.5-9B (base)", "reward": "resolved * (0.7 + 0.3 * compliance)",
                                                               "compliance": "0.3 artifact + 0.3 accuracy + 0.4 action", "episodes_dir": str(out / f"episodes_{a.tag}")})  # fmt: skip
    print(f"wandb run: {run.entity}/{run.project}/{run.id}", flush=True)
    seen: dict[str, dict] = {}
    logged = -1
    while True:
        finished = a.once or done_mark.exists()  # read the mark before the files: nothing is written after it
        for path in glob.glob(str(out / f"episodes_{a.tag}" / "**" / "*.json"), recursive=True):
            if path not in seen:
                rec = read(path)
                if rec is not None:
                    seen[path] = rec
        rows = [r for r in seen.values() if r]
        if rows and len(rows) != logged:
            s = summary(rows, split_of)
            run.log(s, step=len(rows))
            logged = len(rows)
            print(f"{time.strftime('%m-%d %H:%M:%S')} n={len(rows)} resolved={s['resolved']:.3f} compliance={s.get('compliance', 0):.3f} reward={s['reward']:.3f}", flush=True)
        if finished:
            break
        time.sleep(interval)
    if rows:
        groups = sorted({k for r in rows for k in r["signals"] if k.startswith("group.")})
        table = wandb.Table(columns=["task_id", "split", "resolved", "compliance", *groups, "gates_failed", "steps", "termination"])
        for r in sorted(rows, key=lambda r: r["task_id"]):
            table.add_data(r["task_id"], split_of.get(r["task_id"], ""), r["resolved"], r["signals"].get("compliance"), *[r["signals"].get(g) for g in groups],
                           r["signals"].get("gates_failed"), r["steps"], r["termination"])  # fmt: skip
        run.log({"runs": table}, step=len(rows))
        for k, v in summary(rows, split_of).items():
            run.summary[k] = v
    run.finish()


if __name__ == "__main__":
    main()
