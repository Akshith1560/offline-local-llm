#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${CODESPACES:-}" == "true" ]] || { echo "Run inside your own GitHub Codespace."; exit 1; }
: "${CODESPACE_NAME:?Missing Codespace name}"
: "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:?Missing forwarding domain}"
command -v ollama >/dev/null
[[ -x .venv/bin/python ]] || { echo "Run scripts/free_cloud_prepare.sh first."; exit 1; }
umask 077
mkdir -p .free-cloud
chmod 700 .free-cloud
if [[ ! -s .free-cloud/api-key ]]; then openssl rand -hex 32 > .free-cloud/api-key; fi
chmod 600 .free-cloud/api-key
export API_KEY="$(cat .free-cloud/api-key)"
export CLOUD_MODE=1
export CLOUD_ORIGIN="https://$CODESPACE_NAME-8000.$GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"
export HOST=127.0.0.1 PORT=8000 LLM_FRAMEWORK=ollama
export OLLAMA_HOST=http://127.0.0.1:11434 OLLAMA_NO_CLOUD=1
export OLLAMA_MODEL=qwen2.5:1.5b EMBEDDING_MODEL=nomic-embed-text
export OLLAMA_MODELS="$PWD/.free-cloud/models"
export VECTOR_DB_PATH="$PWD/.free-cloud/vectors"
export OLLAMA_KEEP_ALIVE=15m OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_CONTEXT_LENGTH=4096
if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Stop the existing Ollama process before starting." >&2; exit 1
fi
ollama serve > /tmp/private-ai-ollama.log 2>&1 &
engine_pid=$!
trap 'kill "$engine_pid" 2>/dev/null || true; wait "$engine_pid" 2>/dev/null || true' EXIT
for i in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:11434/api/tags >/dev/null
ollama list
echo "Use the Ports tab, verify port 8000 is Private, then open the browser preview."
echo "Your API key is in .free-cloud/api-key. Read it privately in your own terminal."
.venv/bin/python backend/app.py
