#!/usr/bin/env bash
# Evaluation on the SWE-bench Pro V2 feature subset: C1, C2 and C6 side by side, so that the conditions share the
# model servers' load.
#
#   recipe/eval/aidlc/scripts/run_pro_feat.sh <run-name> [c1-conc] [c2-conc] [c6-conc]
#
# Tasks: the 106 with a hidden atom (data/swebench_pro_feat/c6-indices.txt) in every condition, so that the three
# are paired; AIDLC_TASK_INDICES overrides the list (comma-separated dataset indices, empty = all 135).
# C6 settings: AIDLC_UAT (on | off) [on], AIDLC_UAT_LEVEL (L0-L3) [L2]; AIDLC_INTERVENTION (on | off) [off] for
# C2 and C6. The agent model and the rest as in run_condition.sh.
#
# Concurrency: long AI-DLC conversations (100-250K tokens) evict each other's prefix cache once their contexts
# exceed the servers' KV cache, and every step then re-prefills its whole context; size the total to the cache
# (about 8 for two servers with 770K-token caches). Launches are 4 s apart so that the rllm result directories
# (named by the launch second) cannot collide.
set -euo pipefail
name=${1:?run-name}; c1=${2:-2}; c2=${3:-3}; c6=${4:-3}
here=$(cd "$(dirname "$0")" && pwd)
bench=$(cd "$here/.." && pwd)
out="$bench/out/runs/$name"
idx=${AIDLC_TASK_INDICES-$(cat "$bench/data/swebench_pro_feat/c6-indices.txt")}
uat=${AIDLC_UAT:-on}; level=${AIDLC_UAT_LEVEL:-L2}; intervention=${AIDLC_INTERVENTION:-off}
c6label=$([ "$uat" = on ] && echo "c6-$level" || echo c6-nouat)
mkdir -p "$out/configs"
for spec in "c1:c1:$c1" "c2:c2:$c2" "c6:$c6label:$c6"; do
    IFS=: read -r cond label conc <<< "$spec"
    cfg="$out/configs/aidlc-$label.yaml"
    {
        sed '/^intervention:/d; /^uat:/d; /^uat_level:/d' "$bench/config/aidlc-$cond.yaml"
        if [ "$cond" != c1 ]; then echo "intervention: \"$intervention\""; fi
        if [ "$cond" = c6 ]; then echo "uat: \"$uat\""; echo "uat_level: $level"; fi
    } > "$cfg"
    AIDLC_LABEL=$label AIDLC_CONFIG=$cfg nohup "$here/run_condition.sh" "$cond" "$conc" "$name" ${idx:+--task-indices "$idx"} > "$out/$label.log" 2>&1 &
    echo "started $label (concurrency $conc, pid $!)"
    sleep 4
done
