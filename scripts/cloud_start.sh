#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
if [[ ! -f .cloud.env ]]; then
  printf 'API_KEY=%s\nCLOUD_ORIGIN=\n' "$(openssl rand -hex 32)" > .cloud.env
fi
chmod 600 .cloud.env
args=(--env-file .cloud.env -p private-ai-cloud -f docker/docker-compose.yml -f docker/compose.cloud.yml)
mode="${1:-cpu}"
case "$mode" in
  cpu) ;;
  gpu) args+=(-f docker/compose.gpu.yml) ;;
  *) echo "Usage: bash scripts/cloud_start.sh [cpu|gpu]" >&2; exit 2 ;;
esac
docker compose "${args[@]}" config --quiet
docker compose "${args[@]}" up -d --no-build --pull never
docker compose "${args[@]}" ps
echo "Use authenticated SSH tunnel to 127.0.0.1:8000; keep .cloud.env private."
