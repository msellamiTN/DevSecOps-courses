#!/usr/bin/env bash
# L01-04 helper: starts the shared Vault sandbox and launches the dedicated
# PostgreSQL container (lab-pg) on Vault's private Docker network.
# Safe to repeat: an existing lab-pg is reused, a fresh one is created only
# if absent, and the root password file is generated once.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"
PG_IMAGE='postgres:16.4-alpine@sha256:5660c2cbfea50c7a9127d17dc4e48543eedd3d7a41a595a2dfa572471e37e64c'

for cmd in docker openssl; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "ERROR: $cmd is required." >&2; exit 1; }
done

echo "==> Starting the shared Vault sandbox..."
bash "$MODULE_DIR/scripts/start.sh"

cd "$MODULE_DIR"
set -a; . ./.env; set +a
VAULT_CID="$(docker compose ps -q vault)"
VAULT_NETWORK="$(docker inspect "$VAULT_CID" --format '{{range $name, $_ := .NetworkSettings.Networks}}{{println $name}}{{end}}' | head -n1)"
[[ -n "$VAULT_NETWORK" ]] || { echo "ERROR: could not discover the Vault Compose network." >&2; exit 1; }

PASSWORD_FILE="$LAB_DIR/.postgres-root-password"
if [[ ! -f "$PASSWORD_FILE" ]]; then
    echo "==> Generating a local PostgreSQL root password (git-ignored, never printed)..."
    umask 077
    openssl rand -hex 32 > "$PASSWORD_FILE"
fi
DB_ROOT_PASSWORD="$(cat "$PASSWORD_FILE")"

if docker inspect lab-pg >/dev/null 2>&1; then
    echo "==> lab-pg already exists — reusing it."
    docker start lab-pg >/dev/null
else
    echo "==> Creating lab-pg on network $VAULT_NETWORK ..."
    docker run -d --name lab-pg --network "$VAULT_NETWORK" --network-alias lab-pg \
        -e POSTGRES_PASSWORD="$DB_ROOT_PASSWORD" -e POSTGRES_DB=appdb \
        -v "$LAB_DIR/fixtures/postgres-init.sql:/docker-entrypoint-initdb.d/10-init.sql:ro" \
        "$PG_IMAGE" >/dev/null
fi

echo "==> Waiting for PostgreSQL to accept connections..."
for i in $(seq 1 60); do
    if docker exec lab-pg pg_isready -U postgres -d appdb >/dev/null 2>&1; then
        echo "==> lab-pg is ready (Docker DNS alias: lab-pg — no host port published)."
        exit 0
    fi
    sleep 1
done
echo "ERROR: lab-pg did not become ready within 60s." >&2
docker logs lab-pg 2>&1 | tail -20
exit 1
