#!/usr/bin/env bash
# Single supervisor under launch.lock. Runs only while the Codespace is awake.
set -uo pipefail
cd "$(dirname "$0")/.."
umask 077
echo "$$" > .free-cloud/supervisor.pid
child=
stop() {
  trap - TERM INT
  if [[ -n "$child" ]]; then
    kill -TERM -- "-$child" 2>/dev/null || true
    wait "$child" || true
  fi
  rm -f .free-cloud/supervisor.pid
  exit 0
}
trap stop INT TERM
failures=0
while (( failures < 5 )); do
  started=$SECONDS
  setsid bash scripts/free_cloud_start.sh &
  child=$!
  bad=0
  while kill -0 "$child" 2>/dev/null; do
    sleep 5
    if curl -fsS --max-time 8 http://127.0.0.1:8000/health >/dev/null 2>&1 &&
       curl -fsS --max-time 5 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
      bad=0
    else
      ((bad+=1))
      if (( bad >= 12 )); then
        kill -TERM -- "-$child" 2>/dev/null || true
        break
      fi
    fi
  done
  wait "$child" || true
  kill -TERM -- "-$child" 2>/dev/null || true
  child=
  if (( SECONDS-started > 300 )); then failures=0; fi
  ((failures+=1))
  echo "Recovery attempt $failures after service exit"
  sleep $((failures*3))
done
rm -f .free-cloud/supervisor.pid
echo "Repeated startup failures. Inspect .free-cloud/runtime.log."
exit 1
