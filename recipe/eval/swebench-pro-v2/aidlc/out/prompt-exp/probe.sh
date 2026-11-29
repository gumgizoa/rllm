#!/usr/bin/env bash
# Prompt experiment probe (2026-11-29): 9B, C2, intervention on, first turn(s) only.
#   probe.sh <variant-name> <prefix-file|-> <rules-dir|-> [max_turns=1] [indices=out/prompt-exp/probe-indices.txt] [conc=6]
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
v=${1:?variant}; prefix=${2:--}; rules=${3:--}; turns=${4:-1}; idxf=${5:-$A/out/prompt-exp/probe-indices.txt}; conc=${6:-6}
name=pexp-$v; out="$A/out/runs/$name"; mkdir -p "$out/configs"
cfg="$out/configs/aidlc-c2-on.yaml"
sed 's/^intervention: "off"/intervention: "on"/' "$A/config/aidlc-c2.yaml" > "$cfg"
echo "max_turns: $turns" >> "$cfg"
[ "$prefix" != "-" ] && echo "instruction_prefix_file: $prefix" >> "$cfg"
[ "$rules" != "-" ] && echo "rules_dir: $rules" >> "$cfg"
AIDLC_LABEL=c2-on AIDLC_CONFIG="$cfg" AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
    AIDLC_MODEL=qwen3_5-9b-base AIDLC_BASE_URL=http://127.0.0.1:18001/v1 \
    nohup "$A/run_condition.sh" c2 "$conc" "$name" --task-indices "$(cat "$idxf")" > "$out/c2-on.log" 2>&1 &
echo "started $name pid=$!"
