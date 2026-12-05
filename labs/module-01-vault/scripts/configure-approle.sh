#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$LAB_DIR"

for tool in docker openssl python3; do
  command -v "$tool" >/dev/null 2>&1 || { echo "ERROR: required tool not found: $tool" >&2; exit 1; }
done
[[ -f .env ]] || { echo "ERROR: .env not found. Run ./scripts/start.sh first." >&2; exit 1; }

set -a
# shellcheck disable=SC1091
. ./.env
set +a

docker compose ps --status running --services | grep -qx vault || {
  echo "ERROR: Vault is not running. Run ./scripts/start.sh first." >&2
  exit 1
}

# Send the root token through stdin, not as a process argument.
vault_cli() {
  printf '%s\n' "$VAULT_DEV_ROOT_TOKEN_ID" | docker compose exec -T vault \
    sh -c 'IFS= read -r VAULT_TOKEN; export VAULT_TOKEN; exec vault "$@"' vault-cli "$@"
}
vault_kv_put() {
  local path="$1"
  local key="$2"
  local value="$3"
  local additional_field="${4:-}"
  if [[ -n "$additional_field" ]]; then
    printf '%s' "$value" | docker compose exec -T vault \
      sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault kv put "$1" "$2=-" "$3"' vault-kv-put "$path" "$key" "$additional_field"
  else
    printf '%s' "$value" | docker compose exec -T vault \
      sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault kv put "$1" "$2=-"' vault-kv-put "$path" "$key"
  fi
}

echo "Enabling KV v2 at secret/ if it is not already mounted..."
if ! vault_cli secrets list -format=json | grep -q '"secret/"'; then
  vault_cli secrets enable -path=secret kv-v2
fi

echo "Writing synthetic SecureBank training records..."
db_password="$(openssl rand -hex 16)"
payments_key="$(openssl rand -hex 16)"
vault_kv_put secret/securebank/db password "$db_password" username=app_reader >/dev/null
vault_kv_put secret/securebank/payments api_key "$payments_key" >/dev/null
unset db_password payments_key

echo "Writing the least-privilege application policy..."
vault_cli policy write app-read /vault/policies/app-read.hcl

echo "Enabling AppRole if it is not already enabled..."
if ! vault_cli auth list -format=json | grep -q '"approle/"'; then
  vault_cli auth enable approle
fi

echo "Creating the SecureBank application role..."
vault_cli write auth/approle/role/securebank-app \
  token_policies=app-read \
  token_ttl=15m \
  token_max_ttl=1h \
  secret_id_ttl=10m \
  secret_id_num_uses=1 >/dev/null

mkdir -p .app-credentials
chmod 700 .app-credentials

# Revoke the previously issued application SecretID before replacing it.
if [[ -f .app-credentials/secret_id ]]; then
  previous_secret_id="$(<.app-credentials/secret_id)"
  printf '%s\n%s\n' "$VAULT_DEV_ROOT_TOKEN_ID" "$previous_secret_id" | docker compose exec -T vault \
    sh -c 'IFS= read -r VAULT_TOKEN; IFS= read -r SECRET_ID; export VAULT_TOKEN; exec vault write auth/approle/role/securebank-app/secret-id/destroy "secret_id=$SECRET_ID"' vault-cleanup >/dev/null 2>&1 || true
  unset previous_secret_id
fi

role_id_json="$(vault_cli read -format=json auth/approle/role/securebank-app/role-id)"
secret_id_json="$(vault_cli write -format=json -f auth/approle/role/securebank-app/secret-id)"

printf '%s' "$role_id_json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["role_id"])' > .app-credentials/role_id
printf '%s' "$secret_id_json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["secret_id"])' > .app-credentials/secret_id
chmod 600 .app-credentials/role_id .app-credentials/secret_id

echo "AppRole configured. Credentials are stored locally with restrictive permissions."
echo "Role: securebank-app | Policy: app-read | SecretID: one use, 10-minute TTL"
echo "Run ./scripts/validate-approle.sh before launching the application."
