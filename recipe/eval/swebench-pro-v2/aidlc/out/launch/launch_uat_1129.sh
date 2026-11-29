#!/usr/bin/env bash
# Acceptance redesign check 2026-11-29 (commit 0d3be521: acceptance-round-N.md + finish, docs rolled back;
# Code Generation asks no questions). Qwen3.8-Flash-Next agent and judge on 8007 only (the local server is
# not up), intervention on, nopreserve sampling. Tasks from diet-flash-next-1127: its context overflows
# (C2 T96; C6 T10, T64) and the C6 tasks resolved only after UAT feedback (T4, T26, T40, T48, T104).
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
name=${1:-uat-flash-next-1129}
out="$A/out/runs/$name"; mkdir -p "$out/configs"
for spec in "c2:c2-on:121:1" "c6:c6-L2-on:9,15,36,54,64,82,132:3"; do
    IFS=: read -r cond label idx conc <<< "$spec"
    sed 's/^intervention: "off"/intervention: "on"/' "$A/config/aidlc-$cond.yaml" > "$out/configs/aidlc-$label.yaml"
    grep -q '^intervention: "on"' "$out/configs/aidlc-$label.yaml" || { echo "bad config $label"; exit 1; }
    AIDLC_LABEL=$label AIDLC_CONFIG="$out/configs/aidlc-$label.yaml" \
        AIDLC_SAMPLING=recipe/eval/swebench-pro-v2/aidlc/config/qwen3_8-flash-next-nopreserve.yaml \
        AIDLC_MODEL=Qwen3.8-Flash-Next AIDLC_BASE_URL=http://27.122.129.133:8007/v1 \
        nohup "$A/run_condition.sh" "$cond" "$conc" "$name" --task-indices "$idx" > "$out/$label.log" 2>&1 &
    echo "started $label conc=$conc pid=$!"
    sleep 4
done
