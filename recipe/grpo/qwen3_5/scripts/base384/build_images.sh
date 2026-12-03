#!/usr/bin/env bash
# Build the 384 task images, from the images.tsv register.py wrote.
#   bash build_images.sh [parallel builds, 12] [file with the ids to build, one per line]
# Each image gets the tag rLLM looks for (rllm-task-<id>) and, when different, the docker_image of its
# task.toml. An existing image is skipped, so the script can be run again after a stop.
# It refuses to start, and stops, when the disk that holds the images has less than MIN_FREE_GB free
# (see image_store_dir in common.sh). 101 images took about 450 GB; all 384 need roughly 1.7 TB.
# Output: $ROOT/build/{status.tsv,logs/<id>.log,done.txt}
set -uo pipefail
source "$(dirname "$0")/common.sh"
B=$ROOT/build; P=${1:-12}; ONLY=${2:-}
mkdir -p "$B/logs"
exec 9>"$B/.lock"; flock -n 9 || { echo "another build is running"; exit 1; }
STORE=$(image_store_dir); FREE=$(image_store_free_gb)
echo "images are stored in $STORE, $FREE GB free (stop below $MIN_FREE_GB GB)"
[ "$FREE" -ge "$MIN_FREE_GB" ] || { echo "not enough space: move the image store first (setup_docker_nvme.sh)"; exit 1; }

one() {
  IFS=$'\t' read -r split id tag alias env <<<"$1"
  local t0=$SECONDS st=ok
  [ -e "$B/stop" ] && return 0
  if [ "$(image_store_free_gb)" -lt "$MIN_FREE_GB" ]; then touch "$B/stop"; echo "low disk space: stopping" >&2; return 0; fi
  if docker image inspect "$tag" >/dev/null 2>&1; then
    st=exists
  else
    # same command as rllm.eval._resolution._build_docker_image
    (cd "$env" && timeout 4200 docker build -t "$tag" --rm . >"$B/logs/$id.log" 2>&1) || st=fail
  fi
  if [ "$st" != fail ] && [ -n "$alias" ] && [ "$alias" != "$tag" ]; then docker tag "$tag" "$alias" || st=fail_tag; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$(date +%m-%d_%H:%M:%S)" "$split" "$id" "$st" "$((SECONDS - t0))" >>"$B/status.tsv"
}
export -f one image_store_dir image_store_free_gb; export B MIN_FREE_GB
rm -f "$B/stop"
if [ -n "$ONLY" ]; then grep -F -f "$ONLY" "$ROOT/images.tsv"; else cat "$ROOT/images.tsv"; fi |
  tr '\n' '\0' | xargs -0 -P "$P" -I{} bash -c 'one "$1"' _ {}
echo "$(date +%m-%d_%H:%M:%S) done: $(cut -f4 "$B/status.tsv" | sort | uniq -c | tr '\n' ' ') free $(image_store_free_gb) GB$([ -e "$B/stop" ] && echo ' STOPPED: low disk space')" >>"$B/done.txt"
tail -1 "$B/done.txt"
