#!/usr/bin/env bash
# Verifies evidence-capture mechanics on a CI host. This is not a learner-VM pass.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CAPTURE="$SCRIPT_DIR/capture-vm-evidence.sh"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
OUT="$TMP_DIR/evidence"

set +e
bash "$CAPTURE" "$OUT" >"$TMP_DIR/capture.log" 2>&1
capture_rc=$?
set -e

for file in manifest.txt preflight.txt SHA256SUMS; do
  if [[ ! -s "$OUT/$file" ]]; then
    echo "TEST FAIL: missing evidence file $file" >&2
    cat "$TMP_DIR/capture.log" >&2
    exit 1
  fi
done

grep -q '^lab_id=L00-01$' "$OUT/manifest.txt"
grep -q '^repository_commit=' "$OUT/manifest.txt"
grep -q '^preflight_exit_code=' "$OUT/manifest.txt"

if command -v sha256sum >/dev/null 2>&1; then
  (cd "$OUT" && sha256sum --check SHA256SUMS)
else
  (cd "$OUT" && shasum -a 256 --check SHA256SUMS)
fi

if [[ "$capture_rc" -eq 0 ]]; then
  grep -q '^preflight_result=PASS$' "$OUT/manifest.txt"
else
  grep -q '^preflight_result=FAIL$' "$OUT/manifest.txt"
fi

echo "TEST PASS: evidence files, manifest, exit status and SHA-256 integrity verified"
echo "NOTE: this CI-host test does not count as Linux VM or Windows/WSL2 VM validation."
