#!/usr/bin/env bash
# L01-04 helper: revokes the minted lease, proves authentication is now denied
# and the PostgreSQL role no longer exists, then writes revoke-evidence.txt.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"
CREDS_FILE="$LAB_DIR/practice/dynamic-creds.json"
EVIDENCE_FILE="$LAB_DIR/practice/revoke-evidence.txt"
PASSWORD_FILE="$LAB_DIR/.postgres-root-password"

[[ -f "$CREDS_FILE" ]] || { echo "ERROR: $CREDS_FILE missing — run scripts/read-dynamic-creds.sh first." >&2; exit 1; }
[[ -f "$PASSWORD_FILE" ]] || { echo "ERROR: $PASSWORD_FILE missing." >&2; exit 1; }

eval "$(python3 - <<'PY' "$CREDS_FILE"
import json, sys
d = json.load(open(sys.argv[1]))
print(f"DYNAMIC_USERNAME={d['data']['username']}")
print(f"DYNAMIC_PASSWORD={d['data']['password']}")
print(f"LEASE_ID={d['lease_id']}")
PY
)"
DB_ROOT_PASSWORD="$(cat "$PASSWORD_FILE")"

cd "$MODULE_DIR"
set -a; . ./.env; set +a

echo "==> Revoking lease (Vault runs revocation_statements on PostgreSQL)..."
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault \
    vault lease revoke -sync "$LEASE_ID"

echo "==> Re-authenticating with the revoked credential (must be denied)..."
if docker exec -e PGPASSWORD="$DYNAMIC_PASSWORD" lab-pg \
    psql -h 127.0.0.1 -U "$DYNAMIC_USERNAME" -d appdb -c 'SELECT 1' 2>/dev/null; then
    echo "ERROR: revoked credential still works." >&2
    exit 1
else
    echo "Authentication correctly denied after revoke."
fi

ROLE_COUNT="$(docker exec -e PGPASSWORD="$DB_ROOT_PASSWORD" lab-pg \
    psql -h 127.0.0.1 -U postgres -d appdb -Atqc \
    "SELECT count(*) FROM pg_roles WHERE rolname = '$DYNAMIC_USERNAME'")"
[[ "$ROLE_COUNT" == "0" ]] || { echo "ERROR: role $DYNAMIC_USERNAME still exists in pg_roles." >&2; exit 1; }

cat > "$EVIDENCE_FILE" <<'EOF'
LEASE_REVOKE=PASS
POST_REVOKE_AUTH=DENIED
POSTGRES_ERROR=AUTHENTICATION_DENIED
ROLE_REMOVED=PASS
EOF
echo "==> Role removed. Evidence -> $EVIDENCE_FILE"
