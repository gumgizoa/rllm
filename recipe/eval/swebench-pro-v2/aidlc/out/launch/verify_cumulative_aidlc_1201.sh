#!/usr/bin/env bash
# Check of the cumulative-token path on AI-DLC rollouts (2026-12-01): C2 and C6 with uat=off (the training setup)
# on 2 SWE-bench Pro tasks of the simulator subset, the 9B on :8205, simulator Qwen3.8 on :8100, judge 8007,
# through a gateway set up like recipe/grpo/qwen3_5 (verify_cumulative_aidlc_1201.py). Then verify_cumulative.py
# on each trace db. Arg 1: preserve_thinking (true | false), arg 2: task indices.
set -uo pipefail
A=/workspace/rllm/recipe/eval/swebench-pro-v2/aidlc
PRESERVE=${1:-true}
IDX=${2:-53,54}
name=verify-cumulative-1201-pt$PRESERVE
out="$A/out/runs/$name"; mkdir -p "$out/configs"
cd /workspace/rllm
export RLLM_HOME=/data/MMI/eungizoa/rllm-home HF_HOME=/data/MMI/eungizoa/.cache/huggingface HF_HUB_OFFLINE=1
set -a; . "$A/.env"; set +a
export PYTHONPATH="$A" AIDLC_RUN_DIR="$out" RLLM_ROLLOUT_TIMEOUT_S=60000 VERIFY_PRESERVE_THINKING=$PRESERVE

for spec in "c2:c2-on" "c6:c6-L2-on-uatoff"; do
    cond=${spec%%:*}; label=${spec#*:}; cfg="$out/configs/aidlc-$label.yaml"
    sed -e 's/^intervention: "off"/intervention: "on"/' -e 's/^sim_model: .*/sim_model: Qwen3.8-Flash-Next/' "$A/config/aidlc-$cond.yaml" > "$cfg"
    { echo "instruction_prefix_file: config/instruction-prefix-start-re.md"
      echo "sim_base_url: http://127.0.0.1:8100/v1"
      [ "$cond" = c6 ] && echo 'uat: "off"'; } >> "$cfg"
    rm -f "$out/$label.db"
    AIDLC_LABEL=$label VERIFY_DB="$out/$label.db" .venv/bin/python "$A/out/launch/verify_cumulative_aidlc_1201.py" \
        swebenchpro_v2_feat --split test --agent aidlc_exp.harness:AidlcOpenHandsHarness --agent-image auto \
        --agent-kwargs "@$cfg" --sampling-params @recipe/eval/config/qwen3_5.yaml --concurrency 2 --sandbox-concurrency 2 \
        --hide-git-history --no-agent-network --verify-network --sandbox-backend docker --no-ui \
        --base-url http://127.0.0.1:8205/v1 --model qwen3_5-9b-base --task-indices "$IDX" \
        --output "$out/rllm-$label.json" > "$out/$label.log" 2>&1 &
    sleep 4
done
wait
for label in c2-on c6-L2-on-uatoff; do
    echo "== $label"
    MODEL_PATH=Qwen/Qwen3.5-9B .venv/bin/python recipe/grpo/qwen3_5/scripts/verify_cumulative.py "$out/$label.db" > "$out/verify-$label.txt" 2>&1
    tail -n 30 "$out/verify-$label.txt"
done
echo "done $(date -u)"
