"""Hidden-atom pipeline: labels, probe rounds, finalize, for one task set.

    python -m aidlc_exp.atoms.pipeline <set> <command> [options]

set       swebench_pro_feat | swe_feature_384 (aidlc_exp.atoms.tasks)
command   all        labels, rounds, finalize, check (every step resumes: finished tasks are skipped)
          labels     stage 1 (aidlc_exp.atoms.labels)
          rounds     stage 2 (aidlc_exp.atoms.probe): prepare, probe, grade per round until every task is done
          prepare / probe / grade --round r   one step of one round
          finalize   stage 3 (aidlc_exp.atoms.finalize) and the c6/c2 index files
          check      consistency of the final files
          status     per task: candidates, derivable, hidden, rounds
          register   swe_feature_384 only: register the rLLM dataset and write dataset-index.json

Working state goes to out/atoms/<set>/, probe rollouts to out/probe-runs/<set>/<run>/, final atoms to data/<set>/.
Needs ANTHROPIC_API_KEY (.env), the task images, and for the probe LiteLLM on :18100:

    (cd recipe/eval/aidlc && set -a && . ./.env && set +a && \\
     litellm --config atoms/config/probe-litellm.yaml --host 127.0.0.1 --port 18100 > out/litellm.log 2>&1 &)
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import urllib.request

import anthropic
from aidlc_exp.atoms import finalize, labels, probe
from aidlc_exp.atoms.tasks import SETS, AtomTask, SweFeature384, TaskSet
from aidlc_exp.common import load_env_file


def report(step: str, tasks: list[AtomTask], results: list) -> int:
    failed = 0
    for t, r in zip(tasks, results, strict=True):
        if isinstance(r, BaseException):
            failed += 1
            r = f"{type(r).__name__}: {r}"
        print(f"{step} {t.id}: {r}", flush=True)
    print(f"{step}: {len(tasks) - failed}/{len(tasks)} ok", flush=True)
    return failed


async def each(tasks: list[AtomTask], concurrency: int, fn) -> list:
    sem = asyncio.Semaphore(concurrency)

    async def one(t):
        async with sem:
            return await fn(t)

    return await asyncio.gather(*(one(t) for t in tasks), return_exceptions=True)


def probe_server_up() -> bool:
    try:
        with urllib.request.urlopen(probe.PROBE_BASE_URL.rstrip("/") + "/models", timeout=10):  # noqa: S310 (local proxy)
            return True
    except Exception:
        return False


class Pipeline:
    def __init__(self, ts: TaskSet, args):
        self.ts, self.a = ts, args
        self.tasks = ts.tasks()
        if args.only:
            wanted = set(args.only.split(","))
            self.tasks = [t for t in self.tasks if t.id in wanted]
            if missing := wanted - {t.id for t in self.tasks}:
                sys.exit(f"unknown task ids: {sorted(missing)}")
        self.features = [t for t in self.tasks if t.kind == "feature"]
        self.client = anthropic.AsyncAnthropic(max_retries=4, timeout=1200.0)

    async def labels(self) -> int:
        sem = asyncio.Semaphore(self.a.concurrency)
        results = await asyncio.gather(*(labels.label_task(self.ts, t, self.client, sem) for t in self.tasks), return_exceptions=True)
        return report("labels", self.tasks, [r if isinstance(r, BaseException) else f"{len(r['atoms'])} atoms, {len(r['candidates'])} candidates" for r in results])

    async def prepare(self, rnd: int) -> int:
        return report(f"prepare r{rnd}", self.features, await each(self.features, self.a.concurrency, lambda t: probe.prepare_task(self.ts, t.id, rnd, self.client)))

    async def probe(self, rnd: int) -> int:
        todo = [t.id for t in self.features if probe.needs_probe(self.ts, t.id, rnd)]
        if not todo:
            print(f"round {rnd}: nothing to probe")
            return 0
        if not probe_server_up():
            sys.exit(f"no LiteLLM proxy at {probe.PROBE_BASE_URL} (see the module docstring)")
        log = self.ts.work_dir / f"probe-{self.a.run}-r{rnd}.log"
        code = await probe.run_probe(self.ts, rnd, self.a.run, todo, self.a.probe_concurrency, log)
        print(f"round {rnd}: probe exit {code}")
        return code

    async def grade(self, rnd: int) -> int:
        return report(f"grade r{rnd}", self.features, await each(self.features, self.a.concurrency, lambda t: probe.grade_task(self.ts, t.id, rnd, self.a.run, self.client)))

    async def rounds(self) -> int:
        for rnd in range(self.a.round, probe.MAX_ROUNDS + 1):
            if not any(not probe.load_state(self.ts, t.id).get("done") for t in self.features) and rnd > 1:
                break
            failed = await self.prepare(rnd)
            await self.probe(rnd)
            failed += await self.grade(rnd)
            if failed:
                print(f"round {rnd}: {failed} failures; fix and rerun `rounds --round {rnd}`")
                return failed
        self.status()
        return 0

    async def finalize(self) -> int:
        failed = report("finalize", self.tasks, await each(self.tasks, self.a.concurrency, lambda t: finalize.finalize_task(self.ts, t, self.client)))
        print(f"indices: {finalize.write_indices(self.ts)}")
        return failed

    def check(self) -> int:
        problems = finalize.check(self.ts, self.tasks)
        print(f"check: {len(self.tasks)} tasks, {len(problems)} problems")
        for p in problems:
            print("  " + p)
        return len(problems)

    def status(self) -> None:
        rows = []
        for t in self.features:
            s = probe.load_state(self.ts, t.id)
            if s:
                derived = sum(len(r["derived"]) for r in s["rounds"])
                rows.append((t.id, len(s["candidates"]), derived, len(s["hidden"]), len(s["rounds"]), s.get("done", False)))
        print("task | candidates | derivable | hidden | rounds | done")
        for r in rows:
            print(" | ".join(map(str, r)))
        if rows:
            totals = f"candidates {sum(r[1] for r in rows)}, derivable {sum(r[2] for r in rows)}, hidden {sum(r[3] for r in rows)}"
            print(f"total {len(rows)}: {totals}, done {sum(r[5] for r in rows)}, with hidden {sum(r[3] > 0 for r in rows)}")

    async def all(self) -> int:
        for step in (self.labels, self.rounds, self.finalize):
            if failed := await step():
                return failed
        return self.check()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("\n\n", 1)[1])
    p.add_argument("set", choices=sorted(SETS))
    p.add_argument("command", choices=["all", "labels", "rounds", "prepare", "probe", "grade", "finalize", "check", "status", "register"])
    p.add_argument("--round", type=int, default=1, help="prepare/probe/grade: the round; rounds: the first round")
    p.add_argument("--run", default="probe", help="run name of the probe rollouts")
    p.add_argument("--only", help="comma-separated task ids")
    p.add_argument("--concurrency", type=int, default=16, help="concurrent tasks of the Claude steps")
    p.add_argument("--probe-concurrency", type=int, default=16, help="concurrent probe rollouts")
    a = p.parse_args()
    ts = SETS[a.set]
    if a.command == "register":
        if not isinstance(ts, SweFeature384):
            sys.exit("register: only swe_feature_384 (swebench_pro_feat comes from ../swebench-pro-v2/prepare_swebenchpro_v2.py)")
        ts.register()
        return
    load_env_file()
    pl = Pipeline(ts, a)
    if a.command in ("check", "status"):
        code = pl.check() if a.command == "check" else pl.status()
    else:
        step = getattr(pl, a.command)
        code = asyncio.run(step(a.round) if a.command in ("prepare", "probe", "grade") else step())
    sys.exit(1 if code else 0)


if __name__ == "__main__":
    main()
