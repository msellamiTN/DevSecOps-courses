#!/usr/bin/env bash
# L01-04 helper: builds the practice API image, runs it on Vault's compose
# network (so it resolves `vault` and `lab-pg` by name) and smoke-tests it.
# The Vault token is injected as a runtime env var — never written to the image.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"
API_DIR="$LAB_DIR/practice/api"
[[ -d "$API_DIR" ]] || API_DIR="$LAB_DIR/solution/api"   # fallback to the reference

cd "$MODULE_DIR"
set -a; . ./.env; set +a
VAULT_CID="$(docker compose ps -q vault)"
VAULT_NETWORK="$(docker inspect "$VAULT_CID" --format '{{range $name, $_ := .NetworkSettings.Networks}}{{println $name}}{{end}}' | head -n1)"

# Pre-flight: the API needs lab-pg and the database role minted (Tasks 2-3).
docker ps --format '{{.Names}}' | grep -qx lab-pg || {
    echo "ERROR: lab-pg not running — Task 2 first: bash scripts/start-postgres.sh" >&2; exit 1; }
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault \
    vault read -format=json database/creds/app-readonly >/dev/null 2>&1 || {
    echo "ERROR: database/creds/app-readonly unavailable — Tasks 2-3 first:" >&2
    echo "  bash scripts/start-postgres.sh && bash scripts/configure-database-engine.sh" >&2; exit 1; }

docker build -q -t d2ai-vault-api -f "$API_DIR/Dockerfile" "$API_DIR"
docker rm -f vault-api >/dev/null 2>&1 || true
docker run -d --name vault-api --network "$VAULT_NETWORK" -p 127.0.0.1:8000:8000 \
  -e VAULT_ADDR=http://vault:8200 -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" \
  -e DB_HOST=lab-pg -e DB_NAME=appdb d2ai-vault-api
sleep 2

echo "==> /health:";   curl -fsS http://127.0.0.1:8000/health;   echo
echo "==> /accounts:"; curl -fsS http://127.0.0.1:8000/accounts; echo
