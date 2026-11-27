#!/usr/bin/env bash
# Pull prebuilt SWE task images from the S3-backed registry and tag them with the name
# rLLM's docker backend builds/reuses: rllm-task-<task id, lower-cased>:latest.
#
# Source: s3://kfmai3/coding/swe-feature/images/ (README section 3). A read-only registry:2
# container serves the S3 path on 127.0.0.1:5000 while this runs and is removed on exit.
# Images already present locally are skipped, so the script can be re-run after a failure.
#
#   bash recipe/grpo/qwen3_5/scripts/pull_task_images.sh                      # bugfix288 list
#   bash recipe/grpo/qwen3_5/scripts/pull_task_images.sh path/to/ids.txt      # one task id per line
#   JOBS=8 bash recipe/grpo/qwen3_5/scripts/pull_task_images.sh
#
# Then train with RLLM_REUSE_TASK_IMAGES=1 so the images are used instead of rebuilt.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IDS="${1:-${HERE}/../train_tasks_bugfix288.txt}"
JOBS="${JOBS:-4}"
# First free port from 5001 (5000 is the README's default and may already serve another pull).
if [ -z "${PORT:-}" ]; then
    PORT=5001
    while ss -ltn | awk '{print $4}' | grep -q ":${PORT}\$"; do PORT=$((PORT + 1)); done
fi
NAME="${REGISTRY_NAME:-s3-registry-pull-${PORT}}"
REGION="${REGION:-us-west-2}"
REG="127.0.0.1:${PORT}"
LOG_DIR="${LOG_DIR:-$(mktemp -d)}"
mkdir -p "$LOG_DIR"

[ -f "$IDS" ] || { echo "no id list: $IDS" >&2; exit 1; }

# Image names: same rule as rllm/eval/_resolution.py::_build_docker_image.
mapfile -t WANT < <(grep -v '^\s*$' "$IDS" | sed -E 's/[^a-zA-Z0-9_.-]/-/g' | tr 'A-Z' 'a-z' | sed 's/^/rllm-task-/; s/$/:latest/')
TODO=()
for img in "${WANT[@]}"; do
    docker image inspect "$img" >/dev/null 2>&1 || TODO+=("$img")
done
echo "images: ${#WANT[@]} wanted, $(( ${#WANT[@]} - ${#TODO[@]} )) already local, ${#TODO[@]} to pull"
[ "${#TODO[@]}" -eq 0 ] && exit 0

# Registry container. The host's AWS credentials go in through an env file (mode 600) that is
# deleted right after `docker run`; the EC2 role may not be reachable from inside a container.
cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT
cleanup
ENVF="$(umask 077; mktemp)"
aws configure export-credentials --format env-no-export > "$ENVF"
docker run -d --name "$NAME" -p "${REG}:5000" --env-file "$ENVF" \
    -e REGISTRY_STORAGE=s3 \
    -e REGISTRY_STORAGE_S3_REGION="$REGION" \
    -e REGISTRY_STORAGE_S3_BUCKET=kfmai3 \
    -e REGISTRY_STORAGE_S3_ROOTDIRECTORY=/coding/swe-feature/images/registry \
    -e REGISTRY_STORAGE_DELETE_ENABLED=false \
    -e REGISTRY_STORAGE_MAINTENANCE_READONLY='{"enabled":true}' \
    registry:2.8.3 >/dev/null
rm -f "$ENVF"
for _ in $(seq 30); do curl -sf "http://${REG}/v2/" >/dev/null && break; sleep 1; done
curl -sf "http://${REG}/v2/" >/dev/null || { docker logs "$NAME" | tail -20; echo "registry did not start" >&2; exit 1; }

pull_one() {
    local img="$1" reg="$2" log="$3/$(echo "$1" | tr ':/' '__').log"
    if docker pull -q "${reg}/${img}" >"$log" 2>&1 \
        && docker tag "${reg}/${img}" "$img" \
        && docker rmi "${reg}/${img}" >/dev/null 2>&1; then
        echo "ok   $img"
    else
        echo "FAIL $img (log: $log)"
    fi
}
export -f pull_one
printf '%s\n' "${TODO[@]}" | xargs -P "$JOBS" -I{} bash -c 'pull_one "$1" "$2" "$3"' _ {} "$REG" "$LOG_DIR" | tee "$LOG_DIR/summary.txt"

fail=$(grep -c '^FAIL' "$LOG_DIR/summary.txt" || true)
echo "done: $(( ${#TODO[@]} - fail )) pulled, $fail failed (logs: $LOG_DIR)"
[ "$fail" -eq 0 ]
