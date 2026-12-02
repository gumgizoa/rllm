#!/usr/bin/env bash
# Run one condition of the AI-DLC benchmark with rllm eval.
#
#   recipe/eval/aidlc/scripts/run_condition.sh <c1|c2|c6|probe> <concurrency> <run-name> [extra rllm eval args...]
#
# Run from the rllm repo root. Logs of every rollout go to recipe/eval/aidlc/out/runs/<run-name>/<condition>/...,
# rllm results to $RLLM_HOME/eval_results/. The Claude API key for the user-simulator is read from
# recipe/eval/aidlc/.env. Extra args pass through, e.g. --task-indices 37.
#
# The agent model is reached through archive/lb_proxy.py when several servers serve it (AIDLC_BASE_URL, default
# http://127.0.0.1:18000/v1), which spreads requests over both vLLM ports so that conditions run side
# by side see the same load. AIDLC_CONFIG overrides the agent-kwargs file (default config/aidlc-<cond>.yaml).
# AIDLC_DATASET / AIDLC_SPLIT override the rLLM dataset (default swebenchpro_v2_feat / test).
# AIDLC_SAMPLING overrides the sampling-params file (default recipe/eval/config/qwen3_8-flash-next.yaml),
# AIDLC_ATTEMPTS the attempts per task (default 1), AIDLC_MODEL the model name (default Qwen3.8-Flash-Next). The hidden-atom probe (build_atoms_v3.py) runs
# Claude through config/litellm-claude.yaml with these overrides, AIDLC_PROBE_DIR and AIDLC_RUNS_ROOT
# (the directory of the run directories, default recipe/eval/aidlc/out/runs).
set -euo pipefail
cond=${1:?condition}; conc=${2:?concurrency}; name=${3:?run-name}; shift 3
bench=$(cd "$(dirname "$0")/.." && pwd)  # recipe/eval/aidlc
repo=$(cd "$bench/../../.." && pwd)
cd "$repo"

export RLLM_HOME=${RLLM_HOME:-/data/MMI/eungizoa/rllm-home}
set -a; . "$bench/.env"; set +a
export PYTHONPATH="$bench${PYTHONPATH:+:$PYTHONPATH}"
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
