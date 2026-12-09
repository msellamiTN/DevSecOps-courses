#!/usr/bin/env bash
# Safely restart the L03-03 practice server.
# Only terminate a listener whose command line is this lab's practice/server.py.
set -euo pipefail

PORT=8088
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  echo "[ERROR] Run this script from inside the DevSecOps-courses repository." >&2
  exit 1
}
SERVER="$REPO_ROOT/labs/L03-03-dast-zap/practice/server.py"

if [[ ! -f "$SERVER" ]]; then
  echo "[ERROR] Practice server not found: $SERVER" >&2
  echo "[HINT] Complete Task 1 and copy app/vulnerable_server.py to practice/server.py first." >&2
  exit 1
fi

if ! command -v ss >/dev/null 2>&1; then
  echo "[ERROR] 'ss' is required (provided by iproute2)." >&2
  exit 1
fi

mapfile -t PIDS < <(
  ss -H -ltnp "sport = :$PORT" 2>/dev/null \
    | sed -n 's/.*pid=\([0-9][0-9]*\).*/\1/p' \
    | sort -u
)

if (("${#PIDS[@]}" > 0)); then
  for pid in "${PIDS[@]}"; do
    cmdline="$(ps -p "$pid" -o args= 2>/dev/null || true)"

    # Never kill an unrelated process that happens to use port 8088.
    if [[ "$cmdline" != *"$SERVER"* ]]; then
      echo "[ERROR] Port $PORT is occupied by PID $pid, but it is not this lab's practice server." >&2
      echo "[INFO] Process: ${cmdline:-<process details unavailable>}" >&2
      echo "[SAFEGUARD] No process was terminated. Investigate the listener manually." >&2
      exit 1
    fi

    echo "[INFO] Found previous L03-03 practice server (PID $pid). Stopping it..."
    kill "$pid"

    for attempt in {1..10}; do
      if ! kill -0 "$pid" 2>/dev/null; then
        break
      fi
      sleep 0.5
    done

    if kill -0 "$pid" 2>/dev/null; then
      current_cmdline="$(ps -p "$pid" -o args= 2>/dev/null || true)"
      if [[ "$current_cmdline" == *"$SERVER"* ]]; then
        echo "[WARN] Graceful stop timed out; force-stopping the same lab process (PID $pid)." >&2
        kill -KILL "$pid"
      else
        echo "[ERROR] PID $pid changed identity; refusing to force-stop it." >&2
        exit 1
      fi
    fi
  done
fi

if ss -H -ltn "sport = :$PORT" 2>/dev/null | grep -q .; then
  echo "[ERROR] Port $PORT is still occupied. No new server was started." >&2
  ss -ltnp "sport = :$PORT" >&2 || true
  exit 1
fi

echo "[OK] Port $PORT is free. Starting the updated practice server."
exec python3 "$SERVER"
