#!/usr/bin/env bash
# 9B C1 (no workflow, plain task message, SDK finish tool) on the 106 tasks of out/atoms-v3/c6-task-indices.txt,
# 2026-11-30: the baseline missing from full-qwen35-9b-1126 and full-qwen35-9b-p1-1129. Same agent setup as
# those runs (9B on lb_proxy :18001, sampling qwen3_5.yaml, 250 steps, no condenser); C1 uses no judge or
# simulator. Concurrency 10 = the total of the C2 + C6 runs.
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
name=${1:-c1-qwen35-9b-1130}; conc=${2:-10}
out="$A/out/runs/$name"; mkdir -p "$out/configs"
cp "$A/config/aidlc-c1.yaml" "$out/configs/aidlc-c1.yaml"
AIDLC_LABEL=c1 AIDLC_CONFIG="$out/configs/aidlc-c1.yaml" \
    AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
    AIDLC_MODEL=qwen3_5-9b-base AIDLC_BASE_URL=http://127.0.0.1:18001/v1 \
    nohup "$A/run_condition.sh" c1 "$conc" "$name" --task-indices "$(cat "$A/out/atoms-v3/c6-task-indices.txt")" > "$out/c1.log" 2>&1 &
echo "started $name/c1 conc=$conc pid=$!"
