#!/usr/bin/env bash
# One-command setup of the recognition worker on any Ubuntu VPS (Google Cloud, OVHcloud, Oracle, ...).
# Usage (on the server, inside the uploaded worker/ folder):   bash vps/setup.sh
# Re-run after uploading new code to rebuild and restart.
set -euo pipefail
cd "$(dirname "$0")/.."

ENV_FILE=vps/worker.env
if [ ! -s "$ENV_FILE" ]; then
  echo "Missing $ENV_FILE — copy vps/worker.env.example to $ENV_FILE and fill in the keys." >&2
  exit 1
fi
chmod 600 "$ENV_FILE"

if ! command -v docker >/dev/null; then
  echo "Installing Docker..."
  curl -fsSL https://get.docker.com | sudo sh
fi

# Small VMs: add 2 GB swap so the model build/load doesn't run out of memory.
if ! swapon --show | grep -q .; then
  sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

sudo docker build -t attendance-worker .
sudo docker rm -f attendance-worker 2>/dev/null || true
# Health port bound to localhost only — nothing is exposed to the internet.
sudo docker run -d --name attendance-worker --restart unless-stopped \
  --env-file "$ENV_FILE" -p 127.0.0.1:8080:8080 \
  --log-opt max-size=10m --log-opt max-file=3 \
  attendance-worker

echo "Worker started. Check:  curl -s localhost:8080/   and   sudo docker logs -f attendance-worker"
