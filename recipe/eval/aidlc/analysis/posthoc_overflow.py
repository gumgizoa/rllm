#!/usr/bin/env python3
"""Post-hoc UAT of overflowed rollouts: would the patch they had written pass the hidden tests?

    PYTHONPATH=. /workspace/rllm/.venv/bin/python posthoc_overflow.py <run-name>   (from this directory)

A rollout that ends in ``context_exceeded`` is graded on a reset repository (resolved 0). For each such
C2 / C6-L2 rollout of the run, the saved ``final.patch`` is run through the L2 UAT (hidden F2P and P2P
tests) and the result is written under ``<rollout>/uat/posthoc-final/``. Prints one line per rollout:
``<condition> <instance> posthoc pass|FAIL <f2p failed> <p2p failed>`` (or ``empty patch``).
"""

import glob
import json
import os
import sys
from pathlib import Path

from aidlc_exp import uat

DATASET = Path(os.environ.get("RLLM_HOME", "/data/MMI/eungizoa/rllm-home")) / "datasets" / "swebenchpro_v2_feat"


def main() -> None:
    run = sys.argv[1]
    for s in sorted(glob.glob(f"out/runs/{run}/c[26]*/*/attempt*/summary.json")):
        d = Path(s).parent
        if json.loads(Path(s).read_text()).get("termination") != "context_exceeded":
            continue
        patch = (d / "final.patch").read_text()
        if not patch.strip():
            print(d.parent.parent.name, d.parent.name[9:40], "empty patch", flush=True)
            continue
        iid = d.parent.name
        tests = next(p for p in DATASET.rglob(iid) if (p / "tests").is_dir()) / "tests"
        r = uat.run_uat(instance_id=iid, tests=tests, patch=patch, workdir="/app", log_dir=d / "uat" / "posthoc-final", level="L2")
        verdict = "posthoc pass" if r["passed"] else "posthoc FAIL"
        print(d.parent.parent.name, iid[9:40], verdict, len(r["f2p_failed"]), len(r["p2p_failed"]), flush=True)


if __name__ == "__main__":
    main()
