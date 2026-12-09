#!/usr/bin/env bash
# L01-04 helper: disables the database secrets engine, removes the lab-pg
# container and deletes the local secret files (root password, raw creds).
# The shared Vault sandbox is left running — other Module 01 labs may need it.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"

cd "$MODULE_DIR"
if [[ -f .env ]]; then
    set -a; . ./.env; set +a
    docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault \
        vault secrets disable database 2>/dev/null || true
fi

docker rm -f lab-pg vault-api 2>/dev/null || true
rm -f "$LAB_DIR/.postgres-root-password" "$LAB_DIR/practice/dynamic-creds.json"
echo "==> L01-04 cleanup done (Vault sandbox left running)."
