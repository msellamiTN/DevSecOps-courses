#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$LAB_DIR"

for f in .env .app-credentials/role_id .app-credentials/secret_id; do
  if [[ ! -f "$f" ]]; then
    echo "ERROR: $f is missing. Run start.sh and configure-approle.sh first." >&2
    exit 1
  fi
done

set -a
# shellcheck disable=SC1091
. ./.env
set +a

role_id="$(<.app-credentials/role_id)"
test_secret_id=""
app_token=""

cleanup_test_identity() {
  if [[ -n "$test_secret_id" ]]; then
    docker compose exec -T -e "VAULT_TOKEN=$VAULT_DEV_ROOT_TOKEN_ID" vault \
      vault write auth/approle/role/securebank-app/secret-id/destroy "secret_id=$test_secret_id" >/dev/null 2>&1 || true
  fi
  unset app_token test_secret_id
}
trap cleanup_test_identity EXIT

echo "Creating a temporary one-use SecretID for validation (the application SecretID is preserved)..."
test_secret_json="$(docker compose exec -T -e "VAULT_TOKEN=$VAULT_DEV_ROOT_TOKEN_ID" vault \
  vault write -format=json -f auth/approle/role/securebank-app/secret-id)"
test_secret_id="$(printf '%s' "$test_secret_json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["secret_id"])')"

login_json="$(docker compose exec -T -e "VAULT_TOKEN=$VAULT_DEV_ROOT_TOKEN_ID" vault \
  vault write -format=json auth/approle/login "role_id=$role_id" "secret_id=$test_secret_id")"
app_token="$(printf '%s' "$login_json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["auth"]["client_token"])')"

echo "Checking allowed access to the database secret..."
db_json="$(docker compose exec -T -e "VAULT_TOKEN=$app_token" vault vault kv get -format=json secret/securebank/db)"
printf '%s' "$db_json" | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]["data"]; assert d["username"] == "app_reader"; assert bool(d["password"]); print("PASS: permitted database secret read; password value not displayed")'

echo "Checking that an unrelated payment secret remains denied..."
if docker compose exec -T -e "VAULT_TOKEN=$app_token" vault vault kv get secret/securebank/payments >/dev/null 2>&1; then
  echo "FAIL: AppRole unexpectedly read the protected payments secret." >&2
  exit 1
fi
echo "PASS: unrelated payment secret access denied"

echo "RESULT: APPROLE LEAST-PRIVILEGE VALIDATION PASS"
echo "The application's separate one-use SecretID remains available for L01-03."
