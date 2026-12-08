#!/usr/bin/env bash
# L01-03 helper: issues a fresh one-use SecretID, builds the image, runs the
# learner's app, and captures the evidence file — all in one step. Safe to
# repeat: credentials are regenerated on every invocation, so a consumed
# SecretID never blocks you.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
PRACTICE_APP="$REPO_ROOT/labs/L01-03-vault-app-integration/practice/app.py"
OUTPUT_FILE="$REPO_ROOT/labs/L01-03-vault-app-integration/practice/app-output.txt"

if [[ ! -f "$PRACTICE_APP" ]]; then
    echo "Missing $PRACTICE_APP — create it from L01-03 Task 1 first." >&2
    exit 1
fi

cd "$MODULE_DIR"
echo "==> Issuing a fresh one-use SecretID..."
bash ./scripts/configure-approle.sh >/dev/null
echo "==> Building the application image..."
docker compose --profile application build app
# keep the last run's container inspectable in Portainer (Exited) — remove the previous one first
docker compose rm -sf app >/dev/null 2>&1 || true
echo "==> Running the application container..."
docker compose --profile application run \
    -v "$PRACTICE_APP:/app/app.py:ro" \
    app | tee "$OUTPUT_FILE"
