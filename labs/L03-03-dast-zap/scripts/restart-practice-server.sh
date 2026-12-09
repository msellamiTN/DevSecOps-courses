#!/usr/bin/env bash
# Manage the L03-03 practice server as a user-scoped daemon.
# Only stop a process whose command line identifies this lab's practice/server.py.
set -euo pipefail

PORT=8088
ACTION="\${1:-restart}"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  echo "[ERROR] Run this script from inside the DevSecOps-courses repository." >&2
  exit 1
}
SERVER="$REPO_ROOT/labs/L03-03-dast-zap/practice/server.py"
RUNTIME_BASE="\${XDG_RUNTIME_DIR:-/tmp}"
RUNTIME_DIR="$RUNTIME_BASE/data2ai-l03-03-\${UID}"
PID_FILE="$RUNTIME_DIR/server.pid"
LOG_FILE="$RUNTIME_DIR/server.log"

if [[ ! -f "$SERVER" ]]; then
  echo "[ERROR] Practice server not found: $SERVER" >&2
  echo "[HINT] Complete Task 1 and copy app/vulnerable_server.py to practice/server.py first." >&2
  exit 1
fi
command -v ss >/dev/null 2>&1 || { echo "[ERROR] 'ss' is required (iproute2)." >&2; exit 1; }

mkdir -p "$RUNTIME_DIR"
chmod 700 "$RUNTIME_DIR"
umask 077

listener_pids() {
  ss -H -ltnp "sport = :$PORT" 2>/dev/null | sed -n 's/.*pid=\([0-9][0-9]*\).*/\1/p' | sort -u
}
port_is_listening() {
  ss -H -ltn "sport = :$PORT" 2>/dev/null | grep -q .
}
is_lab_process() {
  local pid="$1" args
  args="$(ps -p "$pid" -o args= 2>/dev/null || true)"
  [[ -n "$args" && "$args" == *"$SERVER"* ]]
}
wait_for_port_free() {
  for _ in {1..20}; do
    port_is_listening || return 0
    sleep 0.25
  done
  return 1
}
stop_server() {
  local -a pids=()
  local pid
  if [[ -f "$PID_FILE" ]]; then
    pid="$(cat "$PID_FILE" 2>/dev/null || true)"
    [[ "$pid" =~ ^[0-9]+$ ]] && pids+=("$pid")
  fi
  while IFS= read -r pid; do
    [[ -n "$pid" ]] && pids+=("$pid")
  done < <(listener_pids)

  if (("\${#pids[@]}" == 0)); then
    if port_is_listening; then
      echo "[ERROR] Port $PORT is occupied, but its PID is not visible. No process was stopped." >&2
      ss -ltnp "sport = :$PORT" >&2 || true
      return 1
    fi
    rm -f "$PID_FILE"
    echo "[INFO] No L03-03 server is running."
    return 0
  fi

  mapfile -t pids < <(printf '%s\n' "\${pids[@]}" | sort -un)
  for pid in "\${pids[@]}"; do
    if ! kill -0 "$pid" 2>/dev/null; then
      continue
    fi
    if ! is_lab_process "$pid"; then
      echo "[ERROR] PID $pid is not this lab's practice/server.py. Refusing to stop it." >&2
      ps -p "$pid" -o pid=,args= >&2 || true
      return 1
    fi
    echo "[INFO] Stopping L03-03 practice server (PID $pid)..."
    kill -TERM "$pid"
    for _ in {1..20}; do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.25
    done
    if kill -0 "$pid" 2>/dev/null; then
      if is_lab_process "$pid"; then
        echo "[WARN] Graceful stop timed out; sending SIGKILL to the same lab process (PID $pid)." >&2
        kill -KILL "$pid"
      else
        echo "[ERROR] PID $pid changed identity; refusing to force-stop it." >&2
        return 1
      fi
    fi
  done

  if ! wait_for_port_free; then
    echo "[ERROR] Port $PORT remains occupied. Inspect the listener; no replacement was started." >&2
    ss -ltnp "sport = :$PORT" >&2 || true
    return 1
  fi
  rm -f "$PID_FILE"
  echo "[OK] L03-03 server stopped; port $PORT is free."
}

start_server() {
  local pid
  local -a pids=()
  if port_is_listening; then
    mapfile -t pids < <(listener_pids)
    if (("\${#pids[@]}" == 1)) && is_lab_process "\${pids[0]}"; then
      echo "[INFO] L03-03 server is already running (PID \${pids[0]})."
      return 0
    fi
    echo "[ERROR] Port $PORT is already occupied by an unverified process. Refusing to start." >&2
    ss -ltnp "sport = :$PORT" >&2 || true
    return 1
  fi

  if [[ -f "$PID_FILE" ]]; then
    pid="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [[ "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
      if is_lab_process "$pid"; then
        echo "[WARN] PID file points to a running lab process, but port $PORT is not listening yet." >&2
        echo "[HINT] Check logs: $0 logs" >&2
        return 1
      fi
      echo "[ERROR] Stale PID file points to an unrelated process; refusing to overwrite it." >&2
      return 1
    fi
    rm -f "$PID_FILE"
  fi

  : >> "$LOG_FILE"
  echo "[INFO] Starting practice server as a background daemon..."
  nohup python3 "$SERVER" >>"$LOG_FILE" 2>&1 </dev/null &
  pid=$!
  printf '%s\n' "$pid" > "$PID_FILE"

  for _ in {1..20}; do
    if port_is_listening; then
      if is_lab_process "$pid"; then
        echo "[OK] L03-03 server started (PID $pid), listening on 127.0.0.1:$PORT."
        echo "[INFO] Logs: $LOG_FILE"
        return 0
      fi
      break
    fi
    if ! kill -0 "$pid" 2>/dev/null; then
      break
    fi
    sleep 0.25
  done

  echo "[ERROR] Server did not become ready on port $PORT." >&2
  tail -n 40 "$LOG_FILE" >&2 || true
  rm -f "$PID_FILE"
  return 1
}

show_status() {
  local -a pids=()
  if port_is_listening; then
    mapfile -t pids < <(listener_pids)
    echo "[INFO] TCP port $PORT is listening."
    if (("\${#pids[@]}" > 0)); then
      for pid in "\${pids[@]}"; do
        ps -p "$pid" -o pid=,args= || true
        is_lab_process "$pid" && echo "[OK] Verified L03-03 practice server." || echo "[WARN] Listener is not verified as this lab's server."
      done
    else
      echo "[WARN] Listener PID is not visible (possibly owned by another user)."
    fi
    if command -v curl >/dev/null 2>&1; then
      curl --silent --show-error --max-time 2 "http://127.0.0.1:$PORT/health" || true
      echo
    fi
  else
    echo "[INFO] Port $PORT is not listening."
  fi
  if [[ -f "$PID_FILE" ]]; then
    echo "[INFO] PID file: $PID_FILE ($(cat "$PID_FILE"))"
  else
    echo "[INFO] No PID file."
  fi
  echo "[INFO] Log file: $LOG_FILE"
}

case "$ACTION" in
  start) start_server ;;
  stop) stop_server ;;
  restart) stop_server; start_server ;;
  status) show_status ;;
  logs) touch "$LOG_FILE"; tail -n 100 -f "$LOG_FILE" ;;
  -h|--help|help)
    cat <<USAGE
Usage: $0 {start|stop|restart|status|logs}
  start    Start in background; do not create a duplicate.
  stop     Stop only a verified L03-03 server process.
  restart  Safely stop the old instance and start the current practice/server.py.
  status   Show listener, PID and health information.
  logs     Follow the daemon log (Ctrl+C exits the log viewer, not the server).

No argument defaults to 'restart' for compatibility with the previous helper.
USAGE
    ;;
  *) echo "[ERROR] Unknown action: $ACTION" >&2; echo "Usage: $0 {start|stop|restart|status|logs}" >&2; exit 2 ;;
esac
