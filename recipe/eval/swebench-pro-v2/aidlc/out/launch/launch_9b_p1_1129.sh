#!/usr/bin/env bash
# 9B full run with the P1 instruction prefix (config/instruction-prefix-start-re.md), 2026-11-29:
# the task message tells the agent to follow the workflow, touch no repository file before Code
# Generation and start with Workspace Detection and Reverse Engineering only. Probe pexp-p1 (first turn,
# 6 tasks): 6/6 no code in turn 1 vs 0/61 on base-qwen35-9b-1129; pexp-p1-full (whole rollouts): 11/12
# went stage by stage to Code Generation. Otherwise the same as launch_9b_base_1129.sh (9B on :18001,
# judge 8007, intervention on, qwen3_5.yaml). Tasks: all 106 of out/atoms-v3/c6-task-indices.txt.
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
name=${1:-full-qwen35-9b-p1-1129}; conc=${2:-5}
out="$A/out/runs/$name"; mkdir -p "$out/configs"
IDX=$(cat "$A/out/atoms-v3/c6-task-indices.txt")
for spec in "c2:c2-on" "c6:c6-L2-on"; do
    cond=${spec%%:*}; label=${spec#*:}; cfg="$out/configs/aidlc-$label.yaml"
    sed 's/^intervention: "off"/intervention: "on"/' "$A/config/aidlc-$cond.yaml" > "$cfg"
    echo "instruction_prefix_file: config/instruction-prefix-start-re.md" >> "$cfg"
    grep -q '^intervention: "on"' "$cfg" || { echo "bad config $label"; exit 1; }
    AIDLC_LABEL=$label AIDLC_CONFIG="$cfg" \
        AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
        AIDLC_MODEL=qwen3_5-9b-base AIDLC_BASE_URL=http://127.0.0.1:18001/v1 \
        nohup "$A/run_condition.sh" "$cond" "$conc" "$name" --task-indices "$IDX" > "$out/$label.log" 2>&1 &
    echo "started $label conc=$conc pid=$!"
    sleep 4
done
