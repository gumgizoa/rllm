#!/usr/bin/env bash
# One vLLM server per GPU for the base model.  serve.sh up|down|status
source "$(dirname "$0")/common.sh"
case "${1:-status}" in
up)
  for i in "${!GPUS[@]}"; do
    g=${GPUS[$i]}; p=${PORTS[$i]}
    docker ps -a --format '{{.Names}}' | grep -qx base384-vllm-gpu$g && continue
    docker run -d --name base384-vllm-gpu$g --runtime nvidia --gpus "\"device=$g\"" --ipc=host \
      -e HF_HUB_OFFLINE=1 -v "$MODEL_DIR":/model:ro -p 127.0.0.1:$p:8000 --entrypoint vllm $VLLM_IMAGE \
      serve /model --served-model-name $NAME --host 0.0.0.0 --port 8000 \
      --max-model-len 262144 --gpu-memory-utilization 0.90 \
      --enable-prefix-caching --mamba-cache-mode align \
      --reasoning-parser qwen3 --enable-auto-tool-choice --tool-call-parser qwen3_xml >/dev/null
  done ;;
down) for g in "${GPUS[@]}"; do docker rm -f base384-vllm-gpu$g >/dev/null 2>&1; done ;;
status) for p in "${PORTS[@]}"; do curl -s -m 5 http://127.0.0.1:$p/v1/models | grep -c "\"$NAME\""; done | paste -sd' ' ;;
esac
