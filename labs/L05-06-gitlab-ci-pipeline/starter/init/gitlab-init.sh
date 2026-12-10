#!/bin/sh
# gitlab-init — one-shot bootstrap for L05-06.
# Waits for GitLab, creates a deterministic root PAT, the securebank-api
# project, an instance runner (docker executor + socket + host network),
# and seeds the masked CI/CD variables the pipeline needs.
# Re-runnable: every step is "create if missing".
set -u
apk add --no-cache curl docker-cli >/dev/null 2>&1

GURL="${GITLAB_URL:-http://127.0.0.1:8929}"   # init runs on host network
PAT="${GITLAB_PAT:-d2ai-lab-pat-0123456789}"
PROJECT="securebank-api"
VMIP=$(ip -4 addr show eth0 2>/dev/null | awk '/inet /{print $2}' | cut -d/ -f1 | head -1)
EXTURL="${GITLAB_EXTERNAL_URL:-http://${VMIP:-127.0.0.1}:8929}"

echo "[gitlab-init] waiting for GitLab to finish booting (3-10 min)…"
i=0
until curl -sf -o /dev/null "$GURL/users/sign_in"; do
  i=$((i+1))
  [ "$i" -gt 120 ] && { echo "[gitlab-init] gitlab never came up"; exit 1; }
  sleep 10
done
echo "[gitlab-init] GitLab is up"

# --- deterministic root PAT (idempotent) -----------------------------------
docker exec data2ai-gitlab gitlab-rails runner \
  "u=User.find_by_username('root'); u.personal_access_tokens.where(name:'lab-ci').destroy_all; t=u.personal_access_tokens.build(name:'lab-ci',scopes:['api','read_repository','write_repository'],expires_at:365.days.from_now); t.set_token('$PAT'); t.save!" \
  >/dev/null && echo "[gitlab-init] PAT ready: $PAT"

# --- root web-UI password (idempotent) ---------------------------------------
# GITLAB_ROOT_PASSWORD only seeds the very first DB init; enforce it every run
# so the documented credential always works (e.g. after volume reuse).
ROOTPW="${GITLAB_ROOT_PASSWORD:-data2ai-lab-password}"
docker exec data2ai-gitlab gitlab-rails runner \
  "u=User.find_by_username('root'); u.password='$ROOTPW'; u.password_confirmation='$ROOTPW'; u.save!" \
  >/dev/null && echo "[gitlab-init] root password enforced"

AUTH="Authorization: Bearer $PAT"

# --- project ----------------------------------------------------------------
PID=$(curl -sf -H "$AUTH" "$GURL/api/v4/projects/root%2F$PROJECT" \
      | sed -n 's/.*"id":\([0-9]*\).*/\1/p' | head -1)
if [ -z "$PID" ]; then
  PID=$(curl -sf -X POST -H "$AUTH" \
        -d "name=$PROJECT" -d visibility=private -d initialize_with_readme=true -d default_branch=main \
        "$GURL/api/v4/projects" | sed -n 's/.*"id":\([0-9]*\).*/\1/p' | head -1)
  echo "[gitlab-init] project created (id=$PID)"
else
  echo "[gitlab-init] project exists (id=$PID)"
fi

# --- instance runner --------------------------------------------------------
GTOKEN=$(curl -sf -X POST -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"runner_type":"instance_type","description":"docker-sock","run_untagged":true,"tag_list":["docker"]}' \
  "$GURL/api/v4/user/runners" | sed -n 's/.*"token":"\([^"]*\)".*/\1/p')
if [ -n "$GTOKEN" ]; then
  docker exec data2ai-gitlab-runner gitlab-runner register --non-interactive \
    --url "$EXTURL" --token "$GTOKEN" --clone-url "$EXTURL" \
    --executor docker --docker-image docker:27-cli \
    --docker-volumes "/var/run/docker.sock:/var/run/docker.sock" \
    --docker-volumes "/cache" \
    --docker-network-mode host \
    >/dev/null 2>&1 && echo "[gitlab-init] runner registered (docker executor, socket, host net)" \
      || echo "[gitlab-init] runner already registered"
fi

# --- CI/CD variables ---------------------------------------------------------
# Pulled from the shared L05-05 platform when reachable; overridable via .env.
# Root token = the vault container's own VAULT_DEV_ROOT_TOKEN_ID env.
VROOT="${VAULT_ROOT_TOKEN:-}"
if [ -z "$VROOT" ]; then
  VROOT=$(docker exec data2ai-vault printenv VAULT_DEV_ROOT_TOKEN_ID 2>/dev/null || true)
fi
DKEY="${DTRACK_API_KEY:-}"
if [ -z "$DKEY" ] && [ -n "$VROOT" ]; then
  DKEY=$(docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN="$VROOT" \
    data2ai-vault vault kv get -field=api_key secret/dtrack 2>/dev/null || true)
fi
# cosign private key: its host path lives in L05-05's practice/.env
# (mounted read-only at /l05.env by the compose file when present).
CKEY="${COSIGN_KEY:-}"
if [ -z "$CKEY" ] && [ -f /l05.env ]; then
  CKPATH=$(sed -n 's/^COSIGN_KEY_PATH=//p' /l05.env | tr -d '"' | head -1)
  [ -n "$CKPATH" ] && \
    CKEY=$(docker run --rm -v "$CKPATH":/k:ro alpine:3.20 cat /k 2>/dev/null || true)
fi
VTOK="${VAULT_TOKEN:-$VROOT}"

setvar () { # name value masked|raw|file
  extra=""
  [ "$3" = "masked" ] && extra="-d masked=true"
  [ "$3" = "file" ]   && extra="-d variable_type=file"   # file vars can't be masked (newlines)
  curl -sf -X POST -H "$AUTH" "$GURL/api/v4/projects/$PID/variables" \
    -d "key=$1" --data-urlencode "value=$2" $extra >/dev/null \
  || curl -sf -X PUT -H "$AUTH" "$GURL/api/v4/projects/$PID/variables/$1" \
    --data-urlencode "value=$2" $extra >/dev/null \
  || echo "[gitlab-init] WARN: variable $1 not set — set it in Settings → CI/CD"
}
[ -n "$VTOK" ] && setvar VAULT_TOKEN "$VTOK" masked
[ -n "$DKEY" ] && setvar DTRACK_API_KEY "$DKEY" masked
[ -n "$CKEY" ] && setvar COSIGN_KEY "$CKEY" file
[ -z "$VTOK$DKEY$CKEY" ] && \
  echo "[gitlab-init] no platform secrets found — set VAULT_TOKEN / DTRACK_API_KEY / COSIGN_KEY in Settings → CI/CD → Variables"

echo "[gitlab-init] done"
