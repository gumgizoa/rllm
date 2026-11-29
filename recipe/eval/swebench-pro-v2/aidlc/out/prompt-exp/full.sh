#!/usr/bin/env bash
# Prompt experiment, whole rollouts: 9B, C2 and C6-L2, intervention on.
#   full.sh <variant-name> <prefix-file|-> <rules-dir|-> [indices-file] [conc per condition]
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
v=${1:?variant}; prefix=${2:--}; rules=${3:--}; idxf=${4:-$A/out/prompt-exp/probe-indices.txt}; conc=${5:-6}
name=pexp-$v; out="$A/out/runs/$name"; mkdir -p "$out/configs"
for spec in "c2:c2-on" "c6:c6-L2-on"; do
    cond=${spec%%:*}; label=${spec#*:}; cfg="$out/configs/aidlc-$label.yaml"
    sed 's/^intervention: "off"/intervention: "on"/' "$A/config/aidlc-$cond.yaml" > "$cfg"
    [ "$prefix" != "-" ] && echo "instruction_prefix_file: $prefix" >> "$cfg"
    [ "$rules" != "-" ] && echo "rules_dir: $rules" >> "$cfg"
    AIDLC_LABEL=$label AIDLC_CONFIG="$cfg" AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
        AIDLC_MODEL=qwen3_5-9b-base AIDLC_BASE_URL=http://127.0.0.1:18001/v1 \
        nohup "$A/run_condition.sh" "$cond" "$conc" "$name" --task-indices "$(cat "$idxf")" > "$out/$label.log" 2>&1 &
    echo "started $name/$label pid=$!"; sleep 4
done
