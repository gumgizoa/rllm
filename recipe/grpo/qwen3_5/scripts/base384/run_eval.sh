#!/usr/bin/env bash
# One pass over the 384 tasks: task i -> shard i % (number of servers).  run_eval.sh <tag>
# env: CONC (sandboxes per server, 6), ATTEMPTS (1), SHARDS, IDX (task indices, with one shard), SKIP_DONE,
#      WANDB (1: wandb_log.py logs the pass as it runs, to $WANDB_ENTITY/$WANDB_PROJECT; 0: off)
# The internet is closed while the agent works (always, in this rllm) and open while grading
# (--verify-network: 23 tasks ask for it in task.toml).
source "$(dirname "$0")/common.sh"
TAG=${1:?tag}
cd "$REPO"; source "$VENV/bin/activate"
export PYTHONPATH=$REPO RLLM_REUSE_TASK_IMAGES=1
NS=${#PORTS[@]}; CONC=${CONC:-6}; ATTEMPTS=${ATTEMPTS:-1}
mkdir -p "$OUT/logs"
rm -f "$OUT/logs/eval_${TAG}.done"
WB=
if [ "${WANDB:-1}" = 1 ]; then  # a separate process: whatever happens to it, the pass goes on
  python "$HERE/wandb_log.py" "$TAG" --out "$OUT" --images "$ROOT/images.tsv" >> "$OUT/logs/wandb_${TAG}.log" 2>&1 &
  WB=$!
fi
PIDS=()
for k in ${SHARDS:-$(seq 0 $((NS-1)))}; do
  idx=${IDX:-$(seq $k $NS $((N-1)) | paste -sd,)}
  port=${PORTS[$k]}
  [ -n "${SKIP_DONE:-}" ] && [ -s "$OUT/${TAG}_s$k.json" ] && continue
  rllm eval $DATASET --split test --task-indices "$idx" \
    --agent recipe.grpo.qwen3_5.workflow_harness:OpenHandsSdkWorkflow \
    --agent-kwargs @"$HERE/agent_tasksonly.yaml" \
    --base-url http://127.0.0.1:$port/v1 --model "$NAME" \
    --sampling-params @recipe/eval/config/qwen3_5.yaml \
    --sandbox-backend docker --hide-git-history --verify-network \
    --attempts $ATTEMPTS --concurrency $CONC --sandbox-concurrency $CONC --no-ui \
    --episodes-dir "$OUT/episodes_${TAG}/s$k" \
    --output "$OUT/${TAG}_s$k.json" \
    > "$OUT/logs/eval_${TAG}_s$k.log" 2>&1 &
  PIDS+=($!)
  echo "[$(date +%m-%d_%T)] started $TAG shard $k -> :$port pid $!" >> "$OUT/logs/eval_${TAG}_chain.log"
done
[ ${#PIDS[@]} -gt 0 ] && wait "${PIDS[@]}"
echo "[$(date +%m-%d_%T)] $TAG all shards exited" >> "$OUT/logs/eval_${TAG}_chain.log"
touch "$OUT/logs/eval_${TAG}.done"   # wandb_log.py reads the last files, writes its table and exits
[ -n "$WB" ] && { wait "$WB" || echo "[$(date +%m-%d_%T)] $TAG wandb logger exited $?" >> "$OUT/logs/eval_${TAG}_chain.log"; }
exit 0
