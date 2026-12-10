#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${CODESPACES:-}" == true ]] || { echo "Codespaces only"; exit 1; }
umask 077
mkdir -p .free-cloud
rm -f .free-cloud/prepared
if ! command -v ollama >/dev/null; then
  installer="$(mktemp)"
  trap 'rm -f "$installer"' EXIT
  curl --fail --silent --show-error --location --proto '=https' https://ollama.com/install.sh -o "$installer"
  bash "$installer"
fi
bash scripts/free_cloud_prepare.sh
touch .free-cloud/prepared
