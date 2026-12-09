#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
BASE_COMPOSE="${REPO_ROOT}/starter/docker-compose.yml"
OVERLAY_COMPOSE="${REPO_ROOT}/starter/observability/docker-compose.observability.yml"

[[ -f "$BASE_COMPOSE" ]] || { echo "ERROR: missing ${BASE_COMPOSE}" >&2; exit 1; }
[[ -f "$OVERLAY_COMPOSE" ]] || { echo "ERROR: missing ${OVERLAY_COMPOSE}" >&2; exit 1; }
command -v docker >/dev/null || { echo "ERROR: Docker CLI is required" >&2; exit 1; }

for f in grafana_admin_password jenkins_metrics_token vault_metrics_token; do
  [[ -s "${REPO_ROOT}/starter/observability/secrets/${f}" ]] || {
    echo "ERROR: missing/empty secret file: ${f}" >&2
    exit 1
  }
done

docker compose \
  -f "$BASE_COMPOSE" \
  -f "$OVERLAY_COMPOSE" \
  config --quiet

echo "PASS: Compose model validates and required secret files exist."
echo "NOTE: This does not prove service health or validate Alloy's runtime behavior."
