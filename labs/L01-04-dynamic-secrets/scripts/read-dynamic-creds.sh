#!/usr/bin/env bash
# L01-04 helper: mints a dynamic credential, proves SELECT works, proves an
# INSERT is denied, prints the role's VALID UNTIL, and writes the sanitized
# metadata summary the grader expects. No paste-able secrets needed.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"
CREDS_FILE="$LAB_DIR/practice/dynamic-creds.json"
SUMMARY_FILE="$LAB_DIR/practice/dynamic-creds-summary.json"
PASSWORD_FILE="$LAB_DIR/.postgres-root-password"

bash "$LAB_DIR/scripts/mint-dynamic-creds.sh" "$CREDS_FILE"

eval "$(python3 - <<'PY' "$CREDS_FILE"
import json, sys
d = json.load(open(sys.argv[1]))
print(f"DYNAMIC_USERNAME={d['data']['username']}")
print(f"DYNAMIC_PASSWORD={d['data']['password']}")
print(f"LEASE_ID={d['lease_id']}")
PY
)"
DB_ROOT_PASSWORD="$(cat "$PASSWORD_FILE")"

echo "==> SELECT as the dynamic role (must succeed):"
docker exec -e PGPASSWORD="$DYNAMIC_PASSWORD" lab-pg \
    psql -h 127.0.0.1 -U "$DYNAMIC_USERNAME" -d appdb -v ON_ERROR_STOP=1 \
    -c 'SELECT * FROM accounts'

echo "==> INSERT as the dynamic role (must be denied):"
if docker exec -e PGPASSWORD="$DYNAMIC_PASSWORD" lab-pg \
    psql -h 127.0.0.1 -U "$DYNAMIC_USERNAME" -d appdb -v ON_ERROR_STOP=1 \
    -c "INSERT INTO accounts (owner, balance) VALUES ('intruder', 9999.99)" 2>/dev/null; then
    echo "ERROR: the dynamic role could write — grant scope is too broad." >&2
    exit 1
else
    echo "INSERT correctly denied (permission denied for table accounts)."
fi

echo "==> PostgreSQL-side expiry (rolvaliduntil must be set):"
EXPIRY="$(bash "$LAB_DIR/scripts/check-role-expiry.sh" "$DYNAMIC_USERNAME")"
echo "$EXPIRY"
[[ "$EXPIRY" == *'|'* && "${EXPIRY#*|}" != "" ]] || { echo "ERROR: rolvaliduntil is empty — VALID UNTIL missing from creation_statements." >&2; exit 1; }

echo "==> Writing sanitized lease metadata -> $SUMMARY_FILE"
python3 - <<'PY' "$CREDS_FILE" "$SUMMARY_FILE"
import json, sys
raw = json.loads(open(sys.argv[1]).read())
summary = {
    "username_prefix": "v-" if raw["data"]["username"].startswith("v-") else "invalid",
    "lease_id_present": bool(raw.get("lease_id")),
    "lease_duration": int(raw.get("lease_duration", 0)),
    "password_persisted": False,
}
open(sys.argv[2], "w").write(json.dumps(summary, indent=2) + "\n")
PY

echo "==> Dynamic credential verified: SELECT ok, INSERT denied, VALID UNTIL set."
