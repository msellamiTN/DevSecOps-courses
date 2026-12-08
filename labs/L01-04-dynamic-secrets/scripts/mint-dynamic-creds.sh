#!/usr/bin/env bash
# L01-04 helper: mints one dynamic credential (a fresh lease + PostgreSQL role)
# and stores the raw Vault response in a mode-0600 local file.
# The raw response contains a password — never print, commit or upload it.
# Usage: mint-dynamic-creds.sh [output-json]   (default: practice/dynamic-creds.json)
# Stdout contract: the LAST stdout line is the dynamic username, so callers can
# do USERNAME="$(bash mint-dynamic-creds.sh /tmp/creds.json)" — all status
# messages go to stderr.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MODULE_DIR="$REPO_ROOT/labs/module-01-vault"
LAB_DIR="$REPO_ROOT/labs/L01-04-dynamic-secrets"

OUT="${1:-$LAB_DIR/practice/dynamic-creds.json}"
[[ "$OUT" != /* ]] && OUT="$LAB_DIR/$OUT"

cd "$MODULE_DIR"
set -a; . ./.env; set +a

echo "==> Revoking any previous leases for this role (drops stale generated roles)..." >&2
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault \
    vault lease revoke -prefix database/creds/app-readonly >/dev/null 2>&1 || true

echo "==> Minting a dynamic credential from database/creds/app-readonly ..." >&2
umask 077
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault \
    vault read -format=json database/creds/app-readonly > "$OUT"
chmod 600 "$OUT"
echo "==> Saved to $OUT (mode 0600 — do not print or commit)" >&2

python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); u=d["data"]["username"]; assert u.startswith("v-"), "unexpected username shape"; print(u)' "$OUT"
