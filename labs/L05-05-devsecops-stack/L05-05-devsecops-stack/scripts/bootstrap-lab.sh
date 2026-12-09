#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

for cmd in docker openssl jq; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "ERROR: missing command: $cmd" >&2; exit 1; }
done
docker compose version >/dev/null 2>&1 || { echo "ERROR: Docker Compose v2 is required." >&2; exit 1; }
[[ -f .env ]] || { echo "ERROR: copy .env.example to .env and configure it first." >&2; exit 1; }
set -a
# shellcheck disable=SC1091
source ./.env
set +a

[[ -n "${VAULT_DEV_ROOT_TOKEN_ID:-}" && "$VAULT_DEV_ROOT_TOKEN_ID" != REPLACE_* ]] || {
  echo "ERROR: set VAULT_DEV_ROOT_TOKEN_ID in .env to a unique random token." >&2; exit 1;
}
[[ -n "${DEPLOY_TOKEN:-}" && "$DEPLOY_TOKEN" != REPLACE_* ]] || {
  echo "ERROR: set DEPLOY_TOKEN in .env to a unique training token." >&2; exit 1;
}

mkdir -p secrets
chmod 700 secrets
for f in grafana_admin_password jenkins_metrics_token vault_metrics_token jenkins_vault_token; do
  touch "secrets/$f"
  chmod 600 "secrets/$f"
done

if [[ ! -s secrets/grafana_admin_password ]]; then
  openssl rand -hex 24 > secrets/grafana_admin_password
  chmod 600 secrets/grafana_admin_password
fi

# Start the controller and Vault first. Jenkins setup can be completed in the browser.
docker compose up -d jenkins vault
printf 'Waiting for Vault readiness'
ready=0
for _ in $(seq 1 45); do
  if docker compose exec -T vault vault status >/dev/null 2>&1; then ready=1; break; fi
  printf '.'
  sleep 2
done
printf '\n'
[[ "$ready" == 1 ]] || { echo "ERROR: Vault did not become ready." >&2; exit 1; }

# Seed the KV v2 secret. This is deliberately an isolated dev-mode lab operation.
docker compose exec -T vault sh -ec 'vault secrets enable -path=secret kv-v2 >/dev/null 2>&1 || true'
docker compose exec -T -e DEPLOY_TOKEN="$DEPLOY_TOKEN" vault sh -ec \
  'vault kv put secret/deploy/securebank deploy_token="$DEPLOY_TOKEN" >/dev/null'

docker compose exec -T vault sh -ec 'vault policy write prometheus-metrics -' \
  < vault/policies/prometheus-metrics.hcl
docker compose exec -T vault sh -ec 'vault policy write jenkins-deploy-read -' \
  < vault/policies/jenkins-deploy-read.hcl

# Enable an audit device for the training instance; logs go to container stdout
# so Alloy can collect them. A production audit sink must be independent/durable.
audit_config="$(docker compose exec -T vault vault audit list -format=json)"
if ! printf '%s' "$audit_config" | jq -e 'has("file/")' >/dev/null; then
  docker compose exec -T vault vault audit enable file file_path=stdout
fi

metrics_token="$(docker compose exec -T vault vault token create -policy=prometheus-metrics -ttl=24h -format=json | jq -r '.auth.client_token')"
jenkins_token="$(docker compose exec -T vault vault token create -policy=jenkins-deploy-read -ttl=24h -format=json | jq -r '.auth.client_token')"
[[ -n "$metrics_token" && "$metrics_token" != null ]] || { echo "ERROR: could not create Vault metrics token." >&2; exit 1; }
[[ -n "$jenkins_token" && "$jenkins_token" != null ]] || { echo "ERROR: could not create Jenkins Vault token." >&2; exit 1; }
printf '%s' "$metrics_token" > secrets/vault_metrics_token
printf '%s' "$jenkins_token" > secrets/jenkins_vault_token
chmod 600 secrets/vault_metrics_token secrets/jenkins_vault_token

cat <<'MSG'
Vault bootstrap completed.

Next:
  1. Open Jenkins at http://127.0.0.1:8080 and complete the setup wizard.
  2. Install/confirm plugins listed in jenkins/controller/plugins.txt.
  3. Create the Jenkins user prometheus-metrics and a dedicated API token.
  4. Create the Dependency-Track API key after its first-time setup.
  5. Add Jenkins credentials:
       vault-lab-token  = contents of secrets/jenkins_vault_token (Secret text)
       dtrack-api-key   = Dependency-Track API key (Secret text)
       cosign-public-key = optional public key (Secret file)
  6. Start remaining services with: docker compose up -d
  7. Paste the Jenkins metrics API token into secrets/jenkins_metrics_token.
  8. Create the inbound node and set JENKINS_AGENT_SECRET in .env, then:
       docker compose --profile agent up -d jenkins-agent

The generated Vault tokens expire after 24 hours. Re-run this bootstrap after
rotating/renewing the training credentials. Do not use this dev-mode setup in
production.
MSG

read -rsp "Paste Jenkins prometheus-metrics API token: " JENKINS_TOKEN
printf '\n'
[[ -n "$JENKINS_TOKEN" ]] || { echo "ERROR: empty Jenkins metrics token." >&2; exit 1; }
printf '%s' "$JENKINS_TOKEN" > secrets/jenkins_metrics_token
unset JENKINS_TOKEN
chmod 600 secrets/jenkins_metrics_token

echo "Bootstrap complete. Secret files are local and excluded from Git."
