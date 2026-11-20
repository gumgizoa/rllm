#!/usr/bin/env bash
# Full AI-DLC SWE experiment on the feature subset: C1, C2 and C6-L2 side by side.
#
#   recipe/eval/swebench-pro-v2/aidlc/run_full.sh <run-name> [c1-conc] [c2-conc] [c6-conc]
#
# Every condition runs the 106 tasks with a hidden atom of atoms-v3 (out/atoms-v3/c6-task-indices.txt);
# AIDLC_TASK_INDICES overrides the list (comma-separated dataset indices, empty = the whole subset).
#
# Default C1 2 + C2 3 + C6-L2 3 = 8. Each vLLM server's KV cache holds about 770K tokens; the active
# conversations' contexts (100-250K tokens each) must fit in the two caches, or their prefixes evict
# each other and every agent step re-prefills its whole context (2026-11-16: at 10-11 rollouts the
# prefix-cache hit rate fell to 8-13% and requests took 66-92 s; at 20 the agent time was about 4x the
# iteration median). The user's limit is 24, but more concurrency lowers the throughput. Launches are 4 s apart so that the rLLM result directories
# (named by the launch second) cannot collide. Run from the rllm repo root.
set -euo pipefail
name=${1:?run-name}; c1=${2:-2}; c2=${3:-3}; c6=${4:-3}
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../../.." && pwd)
cd "$repo"
out="$here/out/runs/$name"
idx=${AIDLC_TASK_INDICES-$(cat "$here/out/atoms-v3/c6-task-indices.txt")}
mkdir -p "$out"
for spec in "c1:c1:$c1" "c2:c2:$c2" "c6:c6-L2:$c6"; do
    cond=${spec%%:*}; rest=${spec#*:}; label=${rest%%:*}; conc=${rest#*:}
    AIDLC_LABEL=$label nohup "$here/run_condition.sh" "$cond" "$conc" "$name" ${idx:+--task-indices "$idx"} > "$out/$label.log" 2>&1 &
    echo "started $label (concurrency $conc, pid $!)"
    sleep 4
done
