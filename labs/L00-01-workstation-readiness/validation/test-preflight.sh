#!/usr/bin/env bash
# Deterministic tests for the L00-01 preflight script.
# Uses a temporary mock Docker CLI; does not call a real Docker daemon.

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PREFLIGHT="$SCRIPT_DIR/preflight.sh"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

MOCK_BIN="$TMP_DIR/bin"
mkdir -p "$MOCK_BIN"

cat > "$MOCK_BIN/docker" <<'MOCK'
#!/usr/bin/env bash
case "${1:-}" in
  --version)
    printf 'Docker version 27.5.1, build academy-test\n'
    ;;
  info)
    if [[ "${MOCK_DOCKER_FAIL:-}" == "info" ]]; then
      exit 1
    fi
    printf 'Server=27.5.1 OS=Data2AI Mock Engine\n'
    ;;
  compose)
    if [[ "${MOCK_DOCKER_FAIL:-}" == "compose" ]]; then
      exit 1
    fi
    printf 'Docker Compose version v2.32.0\n'
    ;;
  *)
    exit 2
    ;;
esac
MOCK
chmod +x "$MOCK_BIN/docker"

TEST_PATH="$MOCK_BIN:/usr/bin:/bin"

# Success path: all mandatory checks must pass.
if ! PATH="$TEST_PATH" bash "$PREFLIGHT" >"$TMP_DIR/pass.log" 2>&1; then
  cat "$TMP_DIR/pass.log" >&2
  echo "TEST FAIL: expected the mocked healthy environment to pass" >&2
  exit 1
fi
grep -q 'PREFLIGHT: PASS' "$TMP_DIR/pass.log"

# Failure path: daemon failure must produce a non-zero exit and clear result.
set +e
MOCK_DOCKER_FAIL=info PATH="$TEST_PATH" bash "$PREFLIGHT" >"$TMP_DIR/fail.log" 2>&1
failure_rc=$?
set -e

if [[ "$failure_rc" -eq 0 ]]; then
  cat "$TMP_DIR/fail.log" >&2
  echo "TEST FAIL: expected the unavailable daemon to fail preflight" >&2
  exit 1
fi
grep -q 'PREFLIGHT: FAIL' "$TMP_DIR/fail.log"

echo "TEST PASS: healthy environment accepted; unavailable daemon rejected"
