# Shared settings: base Qwen3.5-9B on the 384 bugfix + feature tasks with the tasks-only workflow.
# Defaults are for an AWS GPU instance (NVMe at /opt/dlami/nvme); every value can be set in the environment.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
ROOT=${BASE384_ROOT:-/opt/dlami/nvme/work/base384}
VENV=${VENV:-$REPO/.venv}
export RLLM_HOME=${RLLM_HOME:-$ROOT/rllm-home}
OUT=$ROOT/out
DATASET=swefeat_bugfix_384
N=384
S3_DATA=${S3_DATA:-s3://kfmai3/coding/swe-feature/review-261120/datasets-v2-network-flakyfix-f2pfix-rmfix-384}
DATA_DIR=${DATA_DIR:-$ROOT/datasets/datasets-v2-network-flakyfix-f2pfix-rmfix-384}
MODEL_REPO=Qwen/Qwen3.5-9B
MODEL_REV=c202236235762e1c871ad0ccb60c8ee5ba337b9a
MODEL_DIR=${MODEL_DIR:-$ROOT/models/Qwen3.5-9B}
NAME=Qwen3.5-9B
VLLM_IMAGE=${VLLM_IMAGE:-vllm/vllm-openai:v0.31.0}
read -ra GPUS <<<"${GPUS:-0 1 2 3 4 5 6 7}"
PORT0=${PORT0:-8204}
PORTS=(); for i in "${!GPUS[@]}"; do PORTS+=($((PORT0 + i))); done
# wandb (wandb_log.py; train_verl.sh reads the same variables). A wandb API key belongs to one organization:
# the key must be one made in the organization of this entity, or the run is refused ("cannot access this resource").
export WANDB_ENTITY=${WANDB_ENTITY:-dokpamo} WANDB_PROJECT=${WANDB_PROJECT:-qwen3_5-swe-grpo}
MIN_FREE_GB=${MIN_FREE_GB:-300}       # build_images.sh stops below this much free space where images are stored

# Where docker keeps image layers. With the containerd image store (docker info: driver-type
# io.containerd.snapshotter.v1) that is containerd's root, NOT docker's data-root: daemon.json alone does
# not move it, /etc/containerd/config.toml `root` does. 101 of these images filled a 470 GB root disk once.
image_store_dir() {
  if docker info 2>/dev/null | grep -q "io.containerd.snapshotter"; then
    local r
    r=$(grep -E '^\s*root\s*=' /etc/containerd/config.toml 2>/dev/null | head -1 | sed -E 's/^[^"]*"([^"]*)".*/\1/')
    echo "${r:-/var/lib/containerd}"
  else
    docker info --format '{{.DockerRootDir}}'
  fi
}
image_store_free_gb() { df -BG --output=avail "$(image_store_dir)" | tail -1 | tr -dc '0-9'; }
