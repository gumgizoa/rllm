#!/usr/bin/env bash
# User simulator on Qwen3.8-Flash-Next instead of Claude, 2026-11-30 (subset check).
# Serving: Qwen3.8-Flash-Next TP4 on GPUs 1,2,4,5 (:8100, /root/venvs/vllm031, vLLM 0.31.0) as the simulator
# (sim_base_url, aidlc_exp/sim_openai.py); Qwen3.5-9B agent on GPU 7 (:8205) alone. Everything else as
# full-qwen35-9b-p1-1129 (P1 prefix, intervention on, judge on 8007, qwen3_5.yaml), so the comparison with
# that run on the same tasks isolates the simulator. Tasks: 10 sampled (seed 1130) from the 106,
# out/launch/simq-indices-1130.txt. Concurrency 2 + 2: one 9B GPU.
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
name=${1:-simq-qwen35-9b-1130}; conc=${2:-2}; idxf=${3:-$A/out/launch/simq-indices-1130.txt}
out="$A/out/runs/$name"; mkdir -p "$out/configs"
for spec in "c2:c2-on" "c6:c6-L2-on"; do
    cond=${spec%%:*}; label=${spec#*:}; cfg="$out/configs/aidlc-$label.yaml"
    sed -e 's/^intervention: "off"/intervention: "on"/' -e 's/^sim_model: .*/sim_model: Qwen3.8-Flash-Next/' "$A/config/aidlc-$cond.yaml" > "$cfg"
    { echo "instruction_prefix_file: config/instruction-prefix-start-re.md"
      echo "sim_base_url: http://127.0.0.1:8100/v1"; } >> "$cfg"
    grep -q '^intervention: "on"' "$cfg" && grep -q '^sim_model: Qwen3.8-Flash-Next' "$cfg" || { echo "bad config $label"; exit 1; }
    AIDLC_LABEL=$label AIDLC_CONFIG="$cfg" AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
        AIDLC_MODEL=qwen3_5-9b-base AIDLC_BASE_URL=http://127.0.0.1:8205/v1 \
        nohup "$A/run_condition.sh" "$cond" "$conc" "$name" --task-indices "$(cat "$idxf")" > "$out/$label.log" 2>&1 &
    echo "started $name/$label conc=$conc pid=$!"; sleep 4
done
