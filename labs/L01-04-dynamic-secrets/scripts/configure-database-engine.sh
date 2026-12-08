#!/usr/bin/env bash
# L01-04 helper: enables Vault's `database` secrets engine (once) and points
# it at lab-pg, then writes the app-readonly role from the practice SQL files.
# Safe to repeat: enable is skipped when the engine is already mounted.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"
PASSWORD_FILE="$LAB_DIR/.postgres-root-password"

[[ -f "$PASSWORD_FILE" ]] || { echo "ERROR: $PASSWORD_FILE missing — run scripts/start-postgres.sh first." >&2; exit 1; }
DB_ROOT_PASSWORD="$(cat "$PASSWORD_FILE")"

cd "$MODULE_DIR"
set -a; . ./.env; set +a

echo "==> Enabling the database secrets engine (skipped if already mounted)..."
if ! docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault \
        vault secrets list -format=json \
        | python3 -c 'import json,sys; sys.exit(0 if "database/" in json.load(sys.stdin) else 1)'; then
    docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault secrets enable database
fi

echo "==> Writing database/config/appdb (connection_url -> lab-pg:5432)..."
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/config/appdb \
    plugin_name=postgresql-database-plugin \
    allowed_roles=app-readonly \
    connection_url='postgresql://{{username}}:{{password}}@lab-pg:5432/appdb?sslmode=disable' \
    username=postgres password="$DB_ROOT_PASSWORD"

bash "$LAB_DIR/scripts/reconfigure-role.sh"
