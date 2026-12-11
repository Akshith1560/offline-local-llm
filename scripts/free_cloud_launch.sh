#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${CODESPACES:-}" == true ]] || { echo "Codespaces only"; exit 1; }
[[ -f .free-cloud/prepared ]] || { echo "Preparation incomplete. Run bash scripts/free_cloud_bootstrap.sh first."; exit 1; }
umask 077
if curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
  echo "Workspace is already responding."
  exit 0
fi
nohup flock -n .free-cloud/launch.lock bash scripts/free_cloud_supervise.sh > .free-cloud/runtime.log 2>&1 < /dev/null &
echo "Check Ports > 8000 (Private) and .free-cloud/runtime.log for readiness."
