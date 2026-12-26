#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${CODESPACES:-}" == true ]] || { echo "Codespaces only"; exit 1; }
umask 077
mkdir -p .free-cloud
rm -f .free-cloud/prepared
if ! command -v ollama >/dev/null; then
  if ! command -v zstd >/dev/null; then
    apt=(sudo apt-get)
    if [[ -f /etc/apt/sources.list.d/debian.sources ]]; then
      apt+=(-o Dir::Etc::sourcelist=sources.list.d/debian.sources -o Dir::Etc::sourceparts=-)
    fi
    "${apt[@]}" update
    "${apt[@]}" install -y zstd
  fi
  installer="$(mktemp)"
  trap 'rm -f "$installer"' EXIT
  curl --fail --silent --show-error --location --proto '=https' https://ollama.com/install.sh -o "$installer"
  bash "$installer"
fi
bash scripts/free_cloud_prepare.sh
touch .free-cloud/prepared
