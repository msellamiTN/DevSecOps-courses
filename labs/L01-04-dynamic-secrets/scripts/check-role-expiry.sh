#!/usr/bin/env bash
# L01-04 helper: shows rolname + rolvaliduntil for a generated dynamic role,
# queried with the PostgreSQL administrative account.
# Usage: check-role-expiry.sh <dynamic-username>
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"
PASSWORD_FILE="$LAB_DIR/.postgres-root-password"

USERNAME="${1:-}"
[[ -n "$USERNAME" ]] || { echo "Usage: $0 <dynamic-username>" >&2; exit 1; }
[[ -f "$PASSWORD_FILE" ]] || { echo "ERROR: $PASSWORD_FILE missing — run scripts/start-postgres.sh first." >&2; exit 1; }
DB_ROOT_PASSWORD="$(cat "$PASSWORD_FILE")"

docker exec -e PGPASSWORD="$DB_ROOT_PASSWORD" lab-pg \
    psql -h 127.0.0.1 -U postgres -d appdb -Atqc \
    "SELECT rolname, rolvaliduntil FROM pg_roles WHERE rolname = '$USERNAME'"
