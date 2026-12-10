#!/bin/sh
# Seeds the agent's secrets into Vault (dev mode) and mints a scoped token
# for agent-api. Idempotent — safe to re-run on every `docker compose up`.
set -eu

export VAULT_ADDR="${VAULT_ADDR:-http://vault:8200}"
export VAULT_TOKEN="${VAULT_DEV_ROOT_TOKEN_ID:?VAULT_DEV_ROOT_TOKEN_ID required}"

echo "[vault-init] waiting for vault..."
until vault status >/dev/null 2>&1; do sleep 2; done

echo "[vault-init] seeding secret/agent/api-tokens"
vault kv put secret/agent/api-tokens \
  analyst="${AGENT_API_TOKEN_ANALYST:?required}" \
  supervisor="${AGENT_API_TOKEN_SUPERVISOR:?required}" >/dev/null

if [ -n "${GITLAB_PAT:-}" ] && [ -n "${GITLAB_URL:-}" ]; then
  echo "[vault-init] seeding secret/agent/gitlab"
  vault kv put secret/agent/gitlab url="$GITLAB_URL" token="$GITLAB_PAT" >/dev/null
fi

if [ -n "${LLM_API_KEY:-}" ] && [ -n "${LLM_BASE_URL:-}" ]; then
  echo "[vault-init] seeding secret/agent/llm"
  vault kv put secret/agent/llm api_key="$LLM_API_KEY" base_url="$LLM_BASE_URL" model="${LLM_MODEL:-}" >/dev/null
fi

echo "[vault-init] writing least-privilege policy"
vault policy write agent-read /seed/policy.hcl >/dev/null

echo "[vault-init] minting scoped agent token -> /agent-token/token"
vault token create -policy=agent-read -period=768h -field=token > /agent-token/token
# readable by the non-root agent container (uid 10001); the volume is mounted read-only
chmod 444 /agent-token/token || true

echo "[vault-init] done"
