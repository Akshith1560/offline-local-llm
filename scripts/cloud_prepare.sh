#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
project=private-ai-cloud
stage=private-ai-cloud-model-staging
if docker container inspect "$stage" >/dev/null 2>&1; then
  echo "Staging container already exists; inspect before proceeding." >&2
  exit 1
fi
if docker compose -p "$project" -f docker/docker-compose.yml ps --status running --quiet ollama | grep -q .; then
  echo "Stop the cloud stack before preparing its model volume." >&2
  exit 1
fi
docker compose -p "$project" -f docker/docker-compose.yml build backend
docker compose -p "$project" -f docker/docker-compose.yml pull ollama
docker volume create "$project"_ollama_data >/dev/null
docker run -d --name "$stage" \
  -e OLLAMA_NO_CLOUD=1 \
  -v "$project"_ollama_data:/root/.ollama ollama/ollama:latest >/dev/null
trap 'docker rm -f "$stage" >/dev/null 2>&1 || true' EXIT
for i in $(seq 1 60); do
  if docker exec "$stage" ollama list >/dev/null 2>&1; then break; fi
  sleep 1
done
docker exec "$stage" ollama pull llama3.2
docker exec "$stage" ollama pull nomic-embed-text
docker exec "$stage" ollama list
echo "Preparation complete; staging container removed on exit."
