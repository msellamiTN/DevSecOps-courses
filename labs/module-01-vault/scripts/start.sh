#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LAB_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$LAB_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: Docker CLI is required." >&2
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "ERROR: Docker daemon is unavailable. Start Docker Engine/Desktop first." >&2
  exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
  echo "ERROR: Docker Compose v2 is required." >&2
  exit 1
fi
if ! command -v openssl >/dev/null 2>&1; then
  echo "ERROR: openssl is required to generate a local random development token." >&2
  exit 1
fi

if [[ ! -f .env ]]; then
  root_token="$(openssl rand -hex 32)"
  umask 077
  {
    printf 'VAULT_IMAGE=hashicorp/vault:2.2.2\n'
    printf 'VAULT_DEV_ROOT_TOKEN_ID=%s\n' "$root_token"
  } > .env
  chmod 600 .env
  unset root_token
fi

# The generated .env contains only a hex token and a fixed image reference.
set -a
# shellcheck disable=SC1091
. ./.env
set +a

if [[ "${VAULT_IMAGE:-}" != "hashicorp/vault:2.2.2" ]]; then
  echo "ERROR: This lab baseline expects hashicorp/vault:2.2.2." >&2
  exit 1
fi
if [[ ! "${VAULT_DEV_ROOT_TOKEN_ID:-}" =~ ^[a-f0-9]{64}$ ]]; then
  echo "ERROR: .env does not contain a valid generated development token. Run cleanup.sh and retry." >&2
  exit 1
fi

echo "Starting the isolated Data2AI Vault sandbox..."
docker compose up -d --wait

echo "Vault sandbox is healthy at http://127.0.0.1:8200"
echo "The development root token remains in the ignored .env file; it is not printed."
