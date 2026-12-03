#!/usr/bin/env bash
# The 384 task folders from S3 and the base model from Hugging Face.  bash fetch.sh
set -euo pipefail
source "$(dirname "$0")/common.sh"
mkdir -p "$DATA_DIR" "$MODEL_DIR"
aws s3 sync "$S3_DATA/" "$DATA_DIR/" --region us-west-2 --only-show-errors
echo "tasks: $(wc -l < "$DATA_DIR/task_ids.txt") listed, $(find "$DATA_DIR" -name task.toml | wc -l) task.toml"
for s in bugfix feat-go; do (cd "$DATA_DIR/$s" && sha256sum -c SHA256SUMS --quiet && echo "$s checksums ok"); done
HF_HOME=$ROOT/hf-cache "$VENV/bin/hf" download $MODEL_REPO --revision $MODEL_REV --local-dir "$MODEL_DIR"
du -sh "$MODEL_DIR"
