#!/usr/bin/env bash
set -euo pipefail

VAULT_CONTAINER_NAME="${VAULT_CONTAINER_NAME:-data2ai-vault}"
read -rsp "Vault dev/root token: " VAULT_ROOT_TOKEN
echo
[[ -n "$VAULT_ROOT_TOKEN" ]] || { echo "ERROR: token cannot be empty" >&2; exit 1; }

# Lab-only routing: Vault writes audit events to container stdout so Alloy
# can collect them. Validate the event format and ensure no raw secret values
# are exposed before using this approach beyond the isolated lab.
docker exec \
  -e VAULT_ADDR="http://127.0.0.1:8200" \
  -e VAULT_TOKEN="$VAULT_ROOT_TOKEN" \
  "$VAULT_CONTAINER_NAME" \
  vault audit enable file file_path=/dev/stdout

unset VAULT_ROOT_TOKEN
echo "Vault audit device enabled to container stdout. Verify collection and redaction in Loki."
