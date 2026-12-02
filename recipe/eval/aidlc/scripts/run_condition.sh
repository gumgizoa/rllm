#!/usr/bin/env bash
# Run one condition of the AI-DLC benchmark with rllm eval.
#
#   recipe/eval/aidlc/scripts/run_condition.sh <c1|c2|c6|probe> <concurrency> <run-name> [extra rllm eval args...]
#
# Needs RLLM_HOME and recipe/eval/aidlc/.env (ANTHROPIC_API_KEY for the user-simulator). Rollout logs go to
# $AIDLC_RUNS_ROOT/<run-name>/<label>/... (default recipe/eval/aidlc/out/runs), the rllm results to
# $RLLM_HOME/eval_results/. Extra args pass through, e.g. --task-indices 3,7.
#
# Environment (defaults in brackets):
#   AIDLC_BASE_URL, AIDLC_MODEL   agent model endpoint and name [http://127.0.0.1:18000/v1, Qwen3.8-Flash-Next]
#   AIDLC_SAMPLING                agent sampling-params file [recipe/eval/config/qwen3_8-flash-next.yaml]
#   AIDLC_CONFIG                  agent-kwargs file [config/aidlc-<condition>.yaml]
#   AIDLC_DATASET, AIDLC_SPLIT    rLLM dataset [swebenchpro_v2_feat, test]
#   AIDLC_ATTEMPTS                attempts per task [1]
#   AIDLC_LABEL                   name of the condition directory and rllm output [the condition]
#   AIDLC_RUNS_ROOT               directory of the run directories [out/runs]
# The hidden-atom probe (aidlc_exp.atoms.probe) sets these itself.
set -euo pipefail
cond=${1:?condition}; conc=${2:?concurrency}; name=${3:?run-name}; shift 3
bench=$(cd "$(dirname "$0")/.." && pwd)  # recipe/eval/aidlc
repo=$(cd "$bench/../../.." && pwd)
cd "$repo"

: "${RLLM_HOME:?set RLLM_HOME}"
set -a; . "$bench/.env"; set +a
runs=${AIDLC_RUNS_ROOT:-$bench/out/runs}
export AIDLC_RUN_DIR="$runs/$name"
mkdir -p "$AIDLC_RUN_DIR"
# the harness enforces the agent budget itself (agent_budget_s in the config); the rollout budget only
# has to leave room for it, the simulator, UAT rounds and the verifier
export RLLM_ROLLOUT_TIMEOUT_S=60000

exec .venv/bin/rllm eval "${AIDLC_DATASET:-swebenchpro_v2_feat}" \
    --split "${AIDLC_SPLIT:-test}" \
    --agent aidlc_exp.harness:AidlcOpenHandsHarness \
    --agent-image auto \
    --agent-kwargs "@${AIDLC_CONFIG:-$bench/config/aidlc-$cond.yaml}" \
    --sampling-params "@${AIDLC_SAMPLING:-recipe/eval/config/qwen3_8-flash-next.yaml}" \
    --attempts "${AIDLC_ATTEMPTS:-1}" \
    --concurrency "$conc" \
    --sandbox-concurrency "$conc" \
    --hide-git-history \
    --no-agent-network \
    --verify-network \
    --sandbox-backend docker \
    --no-ui \
    --base-url "${AIDLC_BASE_URL:-http://127.0.0.1:18000/v1}" \
    --model "${AIDLC_MODEL:-Qwen3.8-Flash-Next}" \
    --output "$runs/$name/rllm-${AIDLC_LABEL:-$cond}.json" \
    "$@"
