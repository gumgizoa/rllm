#!/usr/bin/env bash
# Rerun of the 10 orchestrator_error rollouts of full-qwen35-9b-1126 (docker stream error, simulator str item),
# with the harness/simulator fixes. Same settings as launch_9b_1126.sh.
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
name=full-qwen35-9b-1126-rerun; src="$A/out/runs/full-qwen35-9b-1126"
out="$A/out/runs/$name"; mkdir -p "$out/configs"
for spec in "c2:c2-on:83,96,102" "c6:c6-L2-on:15,16,38,63,82,103,126"; do
    IFS=: read -r cond label idx <<< "$spec"
    cp "$src/configs/aidlc-$label.yaml" "$out/configs/aidlc-$label.yaml"
    AIDLC_LABEL=$label AIDLC_CONFIG="$out/configs/aidlc-$label.yaml" \
        AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
        AIDLC_MODEL=qwen3_5-9b-base AIDLC_BASE_URL=http://127.0.0.1:18001/v1 \
        nohup "$A/run_condition.sh" "$cond" 8 "$name" --task-indices "$idx" > "$out/$label.log" 2>&1 &
    echo "started $label pid=$!"
    sleep 4
done
