#!/usr/bin/env bash
# GRPO under the AI-DLC workflow on the recipe/grpo/qwen3_5 setup: the same launcher, environment (ENV_FILE, default
# recipe/grpo/qwen3_5/.env) and prerequisites, with this recipe's entry point. Arguments are Hydra overrides:
#
#   bash recipe/grpo/aidlc/train_verl.sh rllm.trainer.experiment_name=my-run
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TRAIN_SCRIPT="${HERE}/train.py" exec bash "${HERE}/../qwen3_5/train_verl.sh" "$@"
