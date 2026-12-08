#!/usr/bin/env bash
# L01-04 helper: uploads the role SQL files into the Vault container and
# (re)writes database/roles/app-readonly. Safe to repeat — vault write is
# idempotent and overwrites the previous configuration.
# Usage: reconfigure-role.sh [creation-sql-path]   (default: practice SQL)
#   BREAK passes the weakened starter SQL; FIX calls it with no argument.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"

ROLE_SQL="${1:-$LAB_DIR/practice/database-role.sql}"
[[ "$ROLE_SQL" != /* ]] && ROLE_SQL="$LAB_DIR/$ROLE_SQL"
REV_SQL="$LAB_DIR/practice/revocation-statements.sql"

[[ -f "$ROLE_SQL" ]] || { echo "ERROR: $ROLE_SQL missing — create it first (Task 1)." >&2; exit 1; }
[[ -f "$REV_SQL" ]] || { echo "ERROR: $REV_SQL missing — create it first (Task 1)." >&2; exit 1; }

cd "$MODULE_DIR"
set -a; . ./.env; set +a
VAULT_CID="$(docker compose ps -q vault)"

echo "==> Uploading $(basename "$ROLE_SQL") + revocation-statements.sql into the Vault container..."
docker cp "$ROLE_SQL" "$VAULT_CID":/tmp/database-role.sql
docker cp "$REV_SQL" "$VAULT_CID":/tmp/revocation-statements.sql
# docker cp lands files as root with the SOURCE mode — under a learner-shell
# umask 077 they arrive as 600 and the vault user can't read them.
docker exec -u 0 "$VAULT_CID" chmod 644 /tmp/database-role.sql /tmp/revocation-statements.sql

echo "==> Writing database/roles/app-readonly (default_ttl=10m, max_ttl=1h)..."
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/roles/app-readonly \
    db_name=appdb \
    creation_statements=@/tmp/database-role.sql \
    revocation_statements=@/tmp/revocation-statements.sql \
    default_ttl=10m max_ttl=1h
