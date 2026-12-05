#!/usr/bin/env bash
# Data2AI Academy — L00-01 workstation readiness preflight
# Read-only checks: this script does not install software or change host state.

set -Eeuo pipefail

failures=0

pass() {
  printf 'PASS  %s\n' "$1"
}

warn() {
  printf 'WARN  %s\n' "$1"
}

fail() {
  printf 'FAIL  %s\n' "$1" >&2
  failures=$((failures + 1))
}

section() {
  printf '\n== %s ==\n' "$1"
}

section "Operating system"
if command -v uname >/dev/null 2>&1; then
  printf 'INFO  OS: %s\n' "$(uname -s)"
  printf 'INFO  Architecture: %s\n' "$(uname -m)"
  pass "uname available"
else
  fail "uname is not available"
fi

section "Git"
if command -v git >/dev/null 2>&1; then
  git --version
  pass "Git CLI available"
else
  fail "Git CLI is not installed or not present in PATH"
fi

section "Docker client"
if command -v docker >/dev/null 2>&1; then
  docker --version
  pass "Docker CLI available"
else
  fail "Docker CLI is not installed or not present in PATH"
fi

section "Docker daemon"
if command -v docker >/dev/null 2>&1; then
  if docker info --format 'Server={{.ServerVersion}} OS={{.OperatingSystem}}' 2>/dev/null; then
    pass "Docker daemon is reachable"
  else
    fail "Docker daemon is unavailable or current user cannot access it"
  fi
else
  warn "Skipped daemon check because Docker CLI is unavailable"
fi

section "Docker Compose"
if command -v docker >/dev/null 2>&1 && docker compose version; then
  pass "Docker Compose v2 is available"
else
  fail "Docker Compose v2 plugin is unavailable"
fi

section "Disk space"
if command -v df >/dev/null 2>&1; then
  df -h .
  pass "Disk-space information collected"
else
  warn "df is unavailable; disk-space check skipped"
fi

section "Result"
if (( failures == 0 )); then
  printf 'PREFLIGHT: PASS\n'
  exit 0
fi

printf 'PREFLIGHT: FAIL (%d mandatory check(s) failed)\n' "$failures" >&2
exit 1
