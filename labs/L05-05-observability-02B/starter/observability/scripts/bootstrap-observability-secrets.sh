#!/usr/bin/env bash
set -euo pipefail

# Run from the repository root after Vault is running and Jenkins metrics
# authentication has been configured.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SECRETS_DIR="${SCRIPT_DIR}/../secrets"
VAULT_CONTAINER_NAME="${VAULT_CONTAINER_NAME:-data2ai-vault}"

command -v openssl >/dev/null || { echo "ERROR: openssl is required" >&2; exit 1; }
command -v docker >/dev/null || { echo "ERROR: docker is required" >&2; exit 1; }
command -v jq >/dev/null || { echo "ERROR: jq is required" >&2; exit 1; }

mkdir -p "$SECRETS_DIR"
chmod 700 "$SECRETS_DIR"

if [[ ! -s "${SECRETS_DIR}/grafana_admin_password" ]]; then
  openssl rand -hex 32 > "${SECRETS_DIR}/grafana_admin_password"
  echo "Generated Grafana admin password file. Retrieve it securely for first login."
fi

if [[ ! -s "${SECRETS_DIR}/jenkins_metrics_token" ]]; then
  echo "Create a dedicated Jenkins metrics account and API token first."
  read -rsp "Jenkins metrics API token: " JENKINS_METRICS_TOKEN
  echo
  [[ -n "$JENKINS_METRICS_TOKEN" ]] || { echo "ERROR: token cannot be empty" >&2; exit 1; }
  printf '%s' "$JENKINS_METRICS_TOKEN" > "${SECRETS_DIR}/jenkins_metrics_token"
  unset JENKINS_METRICS_TOKEN
fi

if [[ ! -s "${SECRETS_DIR}/vault_metrics_token" ]]; then
  read -rsp "Vault dev/root token (used only to create scoped metrics token): " VAULT_ROOT_TOKEN
  echo
  [[ -n "$VAULT_ROOT_TOKEN" ]] || { echo "ERROR: Vault token cannot be empty" >&2; exit 1; }

  docker exec -i \
    -e VAULT_ADDR="http://127.0.0.1:8200" \
    -e VAULT_TOKEN="$VAULT_ROOT_TOKEN" \
    "$VAULT_CONTAINER_NAME" \
    vault policy write prometheus-metrics - <<'HCL'
path "sys/metrics" {
  capabilities = ["read"]
}
HCL

  TOKEN_JSON="$(docker exec \
    -e VAULT_ADDR="http://127.0.0.1:8200" \
    -e VAULT_TOKEN="$VAULT_ROOT_TOKEN" \
    "$VAULT_CONTAINER_NAME" \
    vault token create -policy=prometheus-metrics -ttl=24h -format=json)"

  printf '%s' "$TOKEN_JSON" | jq -er '.auth.client_token' > "${SECRETS_DIR}/vault_metrics_token"
  unset VAULT_ROOT_TOKEN TOKEN_JSON
  echo "Created a scoped Vault metrics token with a 24-hour TTL."
fi

chmod 600 "${SECRETS_DIR}"/*
echo "Secret files prepared in ${SECRETS_DIR}."
echo "Do not commit these files. Renew/recreate the Vault metrics token before its TTL expires."
