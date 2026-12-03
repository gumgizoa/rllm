#!/usr/bin/env bash
# Put docker's data and containerd's image store on the NVMe disk, before any image is pulled or built.
# Needs sudo. Run once on a fresh instance:  bash setup_docker_nvme.sh [/opt/dlami/nvme]
set -euo pipefail
NVME=${1:-/opt/dlami/nvme}
[ -d "$NVME" ] || { echo "$NVME does not exist"; exit 1; }
sudo mkdir -p "$NVME/docker" "$NVME/containerd" "$NVME/work"
sudo chown "$USER" "$NVME/work"
# daemon.json: keep what is there (the nvidia runtime), set data-root
sudo python3 - "$NVME/docker" <<'PY'
import json, os, sys
p = "/etc/docker/daemon.json"
cfg = json.load(open(p)) if os.path.exists(p) and os.path.getsize(p) else {}
cfg["data-root"] = sys.argv[1]
json.dump(cfg, open(p, "w"), indent=4)
print("daemon.json data-root ->", sys.argv[1])
PY
# containerd: the root line is commented out by default
C=/etc/containerd/config.toml
[ -f "$C" ] || { sudo mkdir -p /etc/containerd; containerd config default | sudo tee "$C" >/dev/null; }
if grep -qE '^\s*#?\s*root\s*=' "$C"; then
  sudo sed -i -E "0,/^\s*#?\s*root\s*=.*/s||root = \"$NVME/containerd\"|" "$C"
else
  echo "root = \"$NVME/containerd\"" | sudo tee -a "$C" >/dev/null
fi
sudo systemctl restart containerd
sudo systemctl restart docker
source "$(dirname "$0")/common.sh"
echo "images are stored in: $(image_store_dir)  (free $(image_store_free_gb) GB)"
df -h "$(image_store_dir)" | tail -1
