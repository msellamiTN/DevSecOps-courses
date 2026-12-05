#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$LAB_DIR"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a

  if [[ -f .app-credentials/secret_id ]] && docker compose ps --status running --services 2>/dev/null | grep -qx vault; then
    secret_id="$(<.app-credentials/secret_id)"
    docker compose exec -T -e "VAULT_TOKEN=$VAULT_DEV_ROOT_TOKEN_ID" vault \
      vault write auth/approle/role/securebank-app/secret-id/destroy "secret_id=$secret_id" >/dev/null 2>&1 || true
    unset secret_id
  fi
fi

docker compose down --volumes --remove-orphans 2>/dev/null || true
rm -rf .app-credentials .env

echo "Cleanup complete: containers stopped, local AppRole credentials and development token removed."
echo "Vault dev storage was ephemeral; no persistent training secrets remain."
