#!/usr/bin/env bash
# Data2AI Academy L00-01 — sanitized real-environment evidence capture.
# Read-only host inspection plus writes only to the requested evidence directory.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/../../.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="${1:-/tmp/data2ai-l00-01-evidence-$STAMP}"
mkdir -p "$OUTPUT_DIR"

{
  printf 'captured_at_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'lab_id=L00-01\n'
  printf 'platform_kernel=%s\n' "$(uname -s)"
  printf 'architecture=%s\n' "$(uname -m)"
  if [[ -r /etc/os-release ]]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    printf 'os_name=%s\n' "${PRETTY_NAME:-unknown}"
    printf 'os_id=%s\n' "${ID:-unknown}"
    printf 'os_version=%s\n' "${VERSION_ID:-unknown}"
  fi
  if command -v getconf >/dev/null 2>&1; then
    printf 'cpu_count=%s\n' "$(getconf _NPROCESSORS_ONLN 2>/dev/null || printf unknown)"
  fi
  if [[ -r /proc/meminfo ]]; then
    printf 'memory_total=%s\n' "$(awk '/^MemTotal:/ {print $2 " kB"}' /proc/meminfo)"
  elif command -v sysctl >/dev/null 2>&1; then
    printf 'memory_total_bytes=%s\n' "$(sysctl -n hw.memsize 2>/dev/null || printf unknown)"
  fi
  printf 'repository_commit=%s\n' "$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || printf unknown)"
  printf 'git_version=%s\n' "$(git --version 2>/dev/null || printf unavailable)"
  printf 'docker_client=%s\n' "$(docker --version 2>/dev/null || printf unavailable)"
  printf 'docker_compose=%s\n' "$(docker compose version 2>/dev/null || printf unavailable)"
  printf 'docker_server=%s\n' "$(docker info --format 'version={{.ServerVersion}};os={{.OperatingSystem}};arch={{.Architecture}};cpus={{.NCPU}};memory_bytes={{.MemTotal}}' 2>/dev/null || printf unavailable)"
  printf '\n[disk_space]\n'
  df -h "$REPO_ROOT" 2>&1 || true
} > "$OUTPUT_DIR/manifest.txt"

set +e
bash "$SCRIPT_DIR/preflight.sh" > "$OUTPUT_DIR/preflight.txt" 2>&1
PREFLIGHT_RC=$?
set -e

{
  printf 'preflight_exit_code=%s\n' "$PREFLIGHT_RC"
  if [[ "$PREFLIGHT_RC" -eq 0 ]]; then
    printf 'preflight_result=PASS\n'
  else
    printf 'preflight_result=FAIL\n'
  fi
} >> "$OUTPUT_DIR/manifest.txt"

if command -v sha256sum >/dev/null 2>&1; then
  (cd "$OUTPUT_DIR" && sha256sum manifest.txt preflight.txt > SHA256SUMS)
elif command -v shasum >/dev/null 2>&1; then
  (cd "$OUTPUT_DIR" && shasum -a 256 manifest.txt preflight.txt > SHA256SUMS)
else
  echo "FAIL: neither sha256sum nor shasum is available; evidence cannot be integrity-hashed" >&2
  exit 2
fi

printf 'EVIDENCE_DIR=%s\n' "$OUTPUT_DIR"
printf 'PREFLIGHT_EXIT_CODE=%s\n' "$PREFLIGHT_RC"
exit "$PREFLIGHT_RC"
