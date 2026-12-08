#!/usr/bin/env bash
# L02-01 helper: secret scan on the synthetic fixture (or any given file).
#   scan-secret-fixture.sh               -> JSON into practice/secret-fixture.json
#   scan-secret-fixture.sh --table       -> human table on the fixture (BREAK)
#   scan-secret-fixture.sh <path> [--table]
# Never copy the finding's raw value into evidence.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
LAB_DIR="$REPO_ROOT/labs/L02-01-container-scanning"
CONFIG="$LAB_DIR/fixtures/trivy-secret.yaml"
TARGET="$LAB_DIR/fixtures/secret-fixture.conf"
FORMAT="json"

for arg in "$@"; do
    case "$arg" in
        --table) FORMAT="table" ;;
        *) TARGET="$arg" ;;
    esac
done

command -v trivy >/dev/null 2>&1 || { echo "ERROR: trivy is required (see Prerequisites §5)." >&2; exit 1; }

if [[ "$FORMAT" == "table" ]]; then
    trivy fs --secret-config "$CONFIG" --scanners secret --format table "$TARGET"
else
    OUT="$LAB_DIR/practice/secret-fixture.json"
    trivy fs --secret-config "$CONFIG" --scanners secret --format json \
        --output "$OUT" "$TARGET"
    echo "==> Secret-scan report -> $OUT"
fi
