#!/usr/bin/env bash
# 9B baseline on the current rules 2026-11-29 (workflow diet + acceptance redesign, commit 0d3be521 and later):
# Qwen3.5-9B agent (5 single-GPU vLLM servers on GPUs 1,2,4,5,7 behind lb_proxy :18001), judge
# Qwen3.8-Flash-Next on 8007, intervention on, sampling recipe/eval/config/qwen3_5.yaml (same as
# full-qwen35-9b-1126). Tasks: the 31 of diet-flash-next-1127 (out/launch/diet-1127-task-indices.txt).
# Purpose: the effect of the rules alone on 9B, before the prompt change.
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
name=${1:-base-qwen35-9b-1129}; conc=${2:-5}
out="$A/out/runs/$name"; mkdir -p "$out/configs"
IDX=$(cat "$A/out/launch/diet-1127-task-indices.txt")
for spec in "c2:c2-on" "c6:c6-L2-on"; do
    cond=${spec%%:*}; label=${spec#*:}
    sed 's/^intervention: "off"/intervention: "on"/' "$A/config/aidlc-$cond.yaml" > "$out/configs/aidlc-$label.yaml"
    grep -q '^intervention: "on"' "$out/configs/aidlc-$label.yaml" || { echo "bad config $label"; exit 1; }
    AIDLC_LABEL=$label AIDLC_CONFIG="$out/configs/aidlc-$label.yaml" \
        AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
        AIDLC_MODEL=qwen3_5-9b-base AIDLC_BASE_URL=http://127.0.0.1:18001/v1 \
        nohup "$A/run_condition.sh" "$cond" "$conc" "$name" --task-indices "$IDX" > "$out/$label.log" 2>&1 &
    echo "started $label conc=$conc pid=$!"
    sleep 4
done
