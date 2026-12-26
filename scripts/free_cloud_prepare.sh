#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${CODESPACES:-}" == "true" ]] || { echo "Run inside your own GitHub Codespace."; exit 1; }
command -v ollama >/dev/null || { echo "Install Ollama using its official Linux installation instructions, then rerun."; exit 1; }
python -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
export OLLAMA_HOST=http://127.0.0.1:11434
export OLLAMA_NO_CLOUD=1
export OLLAMA_MODELS="$PWD/.free-cloud/models"
mkdir -p "$OLLAMA_MODELS"
if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "An Ollama server is already running. Stop it before preparation to ensure the configured local model directory and cloud-disabled settings." >&2
  exit 1
fi
ollama serve > /tmp/private-ai-ollama.log 2>&1 &
engine_pid=$!
trap 'kill "$engine_pid" 2>/dev/null || true; wait "$engine_pid" 2>/dev/null || true' EXIT
for i in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:11434/api/tags >/dev/null
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text
.venv/bin/python -m pytest backend/tests -q
echo "Preparation finished. Stop the Codespace when not using it."
