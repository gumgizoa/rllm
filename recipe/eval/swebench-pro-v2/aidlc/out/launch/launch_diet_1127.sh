#!/usr/bin/env bash
# Workflow-diet check 2026-11-27: Qwen3.8-Flash-Next agent (local TP4 :8100 + 8007 behind lb_proxy :18000),
# judge on 8007, intervention on, nopreserve sampling, same settings as full-flash-next-1124. Tasks: the 21
# budget failures of full-flash-next-1124 (C2 or C6) plus 10 tasks that ended normally there (seed 1127),
# out/launch/diet-1127-task-indices.txt; rules as of commit fb9d288d (workflow diet).
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
name=${1:-diet-flash-next-1127}; conc=${2:-4}
out="$A/out/runs/$name"; mkdir -p "$out/configs"
IDX=$(cat "$A/out/launch/diet-1127-task-indices.txt")
for spec in "c2:c2-on" "c6:c6-L2-on"; do
    cond=${spec%%:*}; label=${spec#*:}
    sed 's/^intervention: "off"/intervention: "on"/' "$A/config/aidlc-$cond.yaml" > "$out/configs/aidlc-$label.yaml"
    grep -q '^intervention: "on"' "$out/configs/aidlc-$label.yaml" || { echo "bad config $label"; exit 1; }
    AIDLC_LABEL=$label AIDLC_CONFIG="$out/configs/aidlc-$label.yaml" \
        AIDLC_SAMPLING=recipe/eval/swebench-pro-v2/aidlc/config/qwen3_8-flash-next-nopreserve.yaml \
        AIDLC_MODEL=Qwen3.8-Flash-Next AIDLC_BASE_URL=http://127.0.0.1:18000/v1 \
        nohup "$A/run_condition.sh" "$cond" "$conc" "$name" --task-indices "$IDX" > "$out/$label.log" 2>&1 &
    echo "started $label conc=$conc pid=$!"
    sleep 4
done
