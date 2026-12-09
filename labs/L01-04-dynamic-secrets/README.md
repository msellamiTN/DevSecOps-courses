# L01-04 — Dynamic Database Secrets with TTL

> **Version française :** [README-fr.md](README-fr.md)
>
> **Status:** BUILDING (GitHub-hosted G2 runtime pending; G3 clean workstation matrix not run) · Practitioner · 2 hours

## 1. Business Scenario

Static database credentials are shared, difficult to rotate and often outlive their business purpose. SecureBank's rule is: *a database identity must have a bounded lifetime, least privilege and a verifiable revocation path*.

Vault's database secrets engine creates a unique PostgreSQL login for each lease. PostgreSQL enforces the lease expiry through `VALID UNTIL`; Vault revocation runs a `DROP ROLE` statement.

> **Release project — Phase 1/5 — Secrets at runtime.** AppRole authenticated the application (L01-02); now the data-plane credential becomes dynamic too. In scope: Vault + PostgreSQL, dynamic user creation, read-only access, database-side expiry and lease revocation.

## 2. Mission and Deliverables

Configure Vault's `database` secrets engine against PostgreSQL, issue a dynamic credential, prove SELECT works and writes are denied, then revoke the lease and prove the PostgreSQL role no longer exists.

Produce:
- `practice/database-role.sql`: Vault-templated creation statements.
- `practice/dynamic-creds-summary.json`: sanitized lease metadata only.
- `practice/revoke-evidence.txt`: revocation, post-revoke denial and role-removal evidence.
- `practice/validation-evidence.txt`: learner grader output.

**Never commit or upload** the raw Vault response. It contains a password and lease ID. The local file `practice/dynamic-creds.json` is ignored by Git and must be deleted during cleanup.

## 3. Learning Objectives

- Configure Vault's database secrets engine against a PostgreSQL service reachable over a private Docker network.
- Use Vault's `{{name}}`, `{{password}}` and `{{expiration}}` templates.
- Read and interpret a dynamic credential's username, lease ID and TTL without disclosing its value.
- Verify PostgreSQL's `rolvaliduntil` and enforce SELECT-only authorization.
- Revoke the lease and prove that the database role is dropped and can no longer authenticate.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart LR
  Learner[Operator / Vault CLI] -->|read database/creds/app-readonly| V[Vault database engine]
  V -->|Docker DNS: lab-pg:5432| PG[(PostgreSQL 16)]
  V -->|CREATE ROLE + VALID UNTIL| PG
  V -->|short-lived username + password + lease| Learner
  Learner -->|SELECT allowed / INSERT denied| PG
  Revoke[Vault lease revoke] -->|DROP ROLE| PG
```

**Network invariant:** Vault runs in a container. Therefore `127.0.0.1` inside Vault points to Vault itself, not PostgreSQL. The database connection URL must use the shared Docker DNS alias `lab-pg`. PostgreSQL is not published on a host port.

**Security invariants:**
- Root/database bootstrap credentials are generated locally and never stored in the evidence artifact.
- Dynamic passwords and lease IDs remain in a mode-0600 local file that is ignored by Git.
- PostgreSQL enforces expiry independently through `VALID UNTIL`.
- The generated role receives SELECT only on the demo table.
- Revocation must remove the PostgreSQL role, not merely make the grader print a success marker.

## 5. Prerequisites

- Docker Engine/Desktop with Compose support.
- The shared Module 01 Vault sandbox from L01-01.
- `openssl`, `python3` and a shell.
- Internet access only to pull the pinned training images on first use.

## 6. Starter Environment

- `fixtures/postgres-init.sql`: synthetic `accounts` table and rows.
- `starter/database-role.sql`: deliberately incomplete role definition without database-side expiry.
- `starter/revocation-statements.sql`: deliberately incomplete cleanup that fails when grants still depend on the role.
- `solution/database-role.sql`: complete Vault-templated role definition.
- `solution/dynamic-creds.json`: redacted schema example; not a real credential.
- `solution/dynamic-creds-summary.json`: safe metadata example.
- `validation/verify.py`: positive/negative learner artifact grader.
- `scripts/`: paste-proof helpers — `start-postgres.sh`, `configure-database-engine.sh`, `reconfigure-role.sh`, `mint-dynamic-creds.sh`, `read-dynamic-creds.sh`, `check-role-expiry.sh`, `revoke-lease.sh`, `run-api.sh`, `cleanup.sh`.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant V as Vault
    participant PG as PostgreSQL
    participant App as Application
    V->>PG: CREATE ROLE {{name}} VALID UNTIL {{expiration}}
    PG-->>V: role created (lease)
    V-->>App: dynamic username + password (TTL)
    App->>PG: connect + SELECT
    Note over V,PG: TTL expires → lease revoked
    V->>PG: DROP OWNED BY + DROP ROLE
    App->>PG: reconnect attempt
    PG-->>App: AUTHENTICATION_DENIED
```

A static password stored in KV is long-lived and requires manual rotation. A dynamic credential is created on demand: Vault executes `creation_statements` in PostgreSQL, returns the generated identity and associates it with a lease.

Vault's TTL controls the lease lifecycle. PostgreSQL's `VALID UNTIL` is a second enforcement layer: even if Vault becomes unavailable at the expiry boundary, PostgreSQL rejects the expired login. When the lease is revoked, Vault executes `revocation_statements` (here, `DROP ROLE`) and removes the identity.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Complete the role's creation statements

From the repository root — sync `main`, switch to your branch, then create the directory:

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L01-04 2>/dev/null || git switch practice/L01-04   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice"
```

Create `practice/database-role.sql` — copy this code (all three Vault variables + PostgreSQL expiry):

```sql
-- Vault substitutes name, password and expiration when issuing a lease.
CREATE ROLE "{{name}}" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}';
GRANT SELECT ON TABLE accounts TO "{{name}}";
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql")
```

Create `practice/revocation-statements.sql` — copy this code (dependency-safe cleanup):

```sql
-- Remove grants and owned objects in the current database before dropping the role.
DROP OWNED BY "{{name}}";
DROP ROLE "{{name}}";
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made files instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/solution/database-role.sql"        "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/solution/revocation-statements.sql"        "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice"/
```

</details>

Do not grant INSERT, UPDATE, DELETE, ALL, CREATEDB or CREATEROLE. PostgreSQL rejects `DROP ROLE` while grants or owned objects still depend on that role — `DROP OWNED BY` removes those dependencies in the current database before the role is dropped.

### Task 2 — Start PostgreSQL on the same private network as Vault

One command — it starts the shared Vault sandbox, discovers its Compose network, generates the local root password (git-ignored, never printed), launches `lab-pg` and waits for readiness:

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/start-postgres.sh"
```

<details>
<summary>The raw commands the script runs</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
bash scripts/start.sh
set -a; . ./.env; set +a
VAULT_CID="$(docker compose ps -q vault)"
VAULT_NETWORK="$(docker inspect "$VAULT_CID" --format '{{range $name, $_ := .NetworkSettings.Networks}}{{println $name}}{{end}}' | head -n1)"
cd ../..

umask 077
openssl rand -hex 32 > "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password"
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password)"

docker run -d --name lab-pg --network "$VAULT_NETWORK" --network-alias lab-pg \
  -e POSTGRES_PASSWORD="$DB_ROOT_PASSWORD" -e POSTGRES_DB=appdb \
  -v "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/fixtures/postgres-init.sql:/docker-entrypoint-initdb.d/10-init.sql:ro" \
  postgres:16.4-alpine@sha256:5660c2cbfea50c7a9127d17dc4e48543eedd3d7a41a595a2dfa572471e37e64c

until docker exec lab-pg pg_isready -U postgres -d appdb; do sleep 1; done
```

</details>

**Vault web UI** (the dev server serves it by default): `http://127.0.0.1:8200/ui` — sign in with the token from `grep VAULT_DEV_ROOT_TOKEN_ID "$(git rev-parse --show-toplevel)/labs/module-01-vault/.env"`. From a Windows host browser, tunnel first: `vagrant ssh -- -L 8200:127.0.0.1:8200 -N` (keep it running). Once the database engine is configured below, browse **Secrets Engines → `database/`** to see `appdb` and the `app-readonly` role.

Configure the Vault database engine — one command enables the `database` mount (skipped if already mounted), writes `database/config/appdb` against the `lab-pg` DNS alias, then writes `database/roles/app-readonly` from your practice SQL:

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/configure-database-engine.sh"
```

<details>
<summary>The raw commands the script runs</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password")"

docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault secrets enable database
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/config/appdb \
  plugin_name=postgresql-database-plugin \
  allowed_roles=app-readonly \
  connection_url='postgresql://{{username}}:{{password}}@lab-pg:5432/appdb?sslmode=disable' \
  username=postgres password="$DB_ROOT_PASSWORD"

docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql" "$(docker compose ps -q vault)":/tmp/database-role.sql
docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql" "$(docker compose ps -q vault)":/tmp/revocation-statements.sql
docker exec -u 0 "$(docker compose ps -q vault)" chmod 644 /tmp/database-role.sql /tmp/revocation-statements.sql
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/roles/app-readonly \
  db_name=appdb \
  creation_statements=@/tmp/database-role.sql \
  revocation_statements=@/tmp/revocation-statements.sql \
  default_ttl=10m max_ttl=1h
cd ../..
```

</details>

### Task 3 — Read a dynamic credential and test SELECT-only access

The raw Vault response is a secret — the script stores it in a mode-0600 local file and never prints it. It then proves SELECT works, an INSERT is denied, `rolvaliduntil` is set, and writes the sanitized `dynamic-creds-summary.json` (no username, password or lease ID):

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/read-dynamic-creds.sh"
```

<details>
<summary>The raw commands the script runs</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
umask 077
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault read -format=json database/creds/app-readonly \
  > "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/dynamic-creds.json"
chmod 600 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/dynamic-creds.json"
cd ../..

DYNAMIC_USERNAME="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['data']['username'])")"
DYNAMIC_PASSWORD="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['data']['password'])")"
LEASE_ID="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['lease_id'])")"
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password)"

docker exec -e PGPASSWORD="$DYNAMIC_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U "$DYNAMIC_USERNAME" -d appdb -v ON_ERROR_STOP=1 \
  -c 'SELECT * FROM accounts'
```

A read query must succeed. An INSERT must fail with a PostgreSQL permission error. Check the generated role's `rolvaliduntil` using the administrative account.

Create a safe metadata summary. It records no username, password or lease ID:

```bash
python3 - <<'PY'
import json
from pathlib import Path
raw=json.loads(Path("labs/L01-04-dynamic-secrets/practice/dynamic-creds.json").read_text())
summary={
  "username_prefix": "v-" if raw["data"]["username"].startswith("v-") else "invalid",
  "lease_id_present": bool(raw.get("lease_id")),
  "lease_duration": int(raw.get("lease_duration", 0)),
  "password_persisted": False
}
Path("labs/L01-04-dynamic-secrets/practice/dynamic-creds-summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)
PY
```

</details>

### Task 4 — Revoke and prove role deletion

One command — it re-reads the stored credential, revokes the lease, proves authentication is now denied, confirms the role vanished from `pg_roles` and writes `revoke-evidence.txt`:

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/revoke-lease.sh"
```

<details>
<summary>The raw commands the script runs</summary>

```bash
DYNAMIC_USERNAME="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['data']['username'])")"
DYNAMIC_PASSWORD="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['data']['password'])")"
LEASE_ID="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['lease_id'])")"
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password)"

cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault lease revoke -sync "$LEASE_ID"
cd ../..

# Expected: authentication fails because PostgreSQL no longer has the role.
if docker exec -e PGPASSWORD="$DYNAMIC_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U "$DYNAMIC_USERNAME" -d appdb -c 'SELECT 1'; then
  echo "ERROR: revoked credential still works"; exit 1
fi

ROLE_COUNT="$(docker exec -e PGPASSWORD="$DB_ROOT_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U postgres -d appdb -Atqc \
  "SELECT count(*) FROM pg_roles WHERE rolname = '$DYNAMIC_USERNAME'")"
test "$ROLE_COUNT" = "0"

cat > "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revoke-evidence.txt" <<'EOF'
LEASE_REVOKE=PASS
POST_REVOKE_AUTH=DENIED
POSTGRES_ERROR=AUTHENTICATION_DENIED
ROLE_REMOVED=PASS
EOF
```

</details>

### Task 5 — Run the containerized API (Vault → PostgreSQL end-to-end)

> **Requires Tasks 2–3 done** (`lab-pg` running + `app-readonly` role minted) — `run-api.sh` pre-checks both and fails fast with guidance otherwise; the API returns a `502` JSON explaining the missing dependency instead of a bare 500.

Your manual `vault read` + `psql` sequence is exactly what a real service does programmatically at request time:

```mermaid
sequenceDiagram
    participant U as You (curl)
    participant A as vault-api container
    participant V as vault container (8200)
    participant P as lab-pg container

    U->>A: GET /accounts
    A->>V: GET /v1/database/creds/app-readonly<br/>(X-Vault-Token header)
    V->>P: CREATE ROLE v-token-app-readonly-…<br/>VALID UNTIL now+TTL
    V-->>A: {username, password, lease_id, ttl}
    A->>P: psycopg2.connect(user=dynamic, password=dynamic)
    P-->>A: rows + current_user
    A-->>U: 200 JSON {db_user, lease_id, accounts}
    Note over V,P: lease expiry or revoke → Vault DROPs the role:<br/>nothing left to steal — no static secret exists
```

Create `practice/api/app.py` with this content — it performs the HTTP twin of `vault read -format=json database/creds/app-readonly`, then opens a psycopg2 session with the returned username/password:

```python
#!/usr/bin/env python3
"""L01-04 — minimal API reproducing the `vault read database/creds/app-readonly`
flow inside a container: fetch a dynamic lease from Vault, then use it to query
PostgreSQL — what a real service does per-request instead of holding static creds.
"""
import json
import os
import urllib.request

import psycopg2
from flask import Flask, jsonify

VAULT_ADDR = os.environ["VAULT_ADDR"]      # e.g. http://vault:8200 on the shared compose network
VAULT_TOKEN = os.environ["VAULT_TOKEN"]    # injected at runtime — never baked into the image
VAULT_ROLE = os.environ.get("VAULT_ROLE", "app-readonly")
DB_HOST = os.environ.get("DB_HOST", "lab-pg")
DB_NAME = os.environ.get("DB_NAME", "appdb")

app = Flask(__name__)


def dynamic_creds() -> dict:
    """HTTP twin of `vault read -format=json database/creds/<role>`."""
    req = urllib.request.Request(
        f"{VAULT_ADDR}/v1/database/creds/{VAULT_ROLE}",
        headers={"X-Vault-Token": VAULT_TOKEN},
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.load(resp)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/accounts")
def accounts():
    try:
        creds = dynamic_creds()
    except urllib.error.HTTPError as exc:
        return jsonify(
            error=f"Vault creds fetch failed: HTTP {exc.code} — is database/creds/{VAULT_ROLE} configured? (Tasks 2-3)"
        ), 502
    data = creds["data"]
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=data["username"],
            password=data["password"],
            connect_timeout=5,
        )
    except psycopg2.OperationalError as exc:
        return jsonify(
            error=f"Postgres connect failed: {exc} — is lab-pg running on this network? (Task 2)"
        ), 502
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT id, owner, balance::text FROM accounts ORDER BY id")
            rows = [{"id": i, "owner": o, "balance": b} for i, o, b in cur.fetchall()]
            cur.execute("SELECT current_user")
            db_user = cur.fetchone()[0]
    finally:
        conn.close()
    return jsonify(
        db_user=db_user,  # proves the dynamic role connected — not 'postgres'
        lease_id=creds["lease_id"],
        lease_duration_s=creds["lease_duration"],
        accounts=rows,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
```

…`practice/api/requirements.txt`:

```text
flask==3.0.3
psycopg2-binary==2.9.9
```

…and `practice/api/Dockerfile`:

```dockerfile
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER 65534:65534
EXPOSE 8000
CMD ["python", "app.py"]
```

<details>
<summary>⚡ <b>Shortcut</b> — copy the reference instead</summary>

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/solution/api" \
      "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/api"
```

</details>

Build the image, run the container on Vault's private network (so it resolves `vault` and `lab-pg` by name), and smoke-test — one command:

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/run-api.sh"
```

<details>
<summary>The raw commands the script runs</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
VAULT_CID="$(docker compose ps -q vault)"
VAULT_NETWORK="$(docker inspect "$VAULT_CID" --format '{{range $name, $_ := .NetworkSettings.Networks}}{{println $name}}{{end}}' | head -n1)"

docker build -t d2ai-vault-api -f "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/api/Dockerfile" \
  "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/api"
docker run -d --name vault-api --network "$VAULT_NETWORK" -p 127.0.0.1:8000:8000 \
  -e VAULT_ADDR=http://vault:8200 -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" \
  -e DB_HOST=lab-pg -e DB_NAME=appdb d2ai-vault-api
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/accounts
```

</details>

Expected `/accounts` JSON: `db_user` looks like `v-token-app-readonly-…` (a **dynamic** role, not `postgres`), plus `lease_id`, `lease_duration_s`, and the two fixture rows. Save it as evidence:

```bash
curl -fsS http://127.0.0.1:8000/accounts | python3 -m json.tool | tee practice/api-evidence.json
```

> Production note: a real service would authenticate to Vault with AppRole/Kubernetes auth (short-lived token), not the dev root token — the point here is the *runtime fetch*: the image carries zero database credentials.

## 9. VALIDATE — Automated Self-Check

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/validation-evidence.txt"
```

Expect `LAB SCORE: 7/7 PASS`. The grader checks the role template, sanitized lease summary, actual post-revoke denial evidence, SELECT-only scope and the API's Vault→Postgres flow. It does not require a raw password or lease ID.

Knowledge check:
1. Which component enforces expiry: Vault, PostgreSQL or both?
2. Why is `VALID UNTIL` defense in depth beyond the Vault TTL?
3. What does the revocation statement do in PostgreSQL?
4. Why must the raw Vault response stay outside Git and CI artifacts?

## 10. BREAK — Controlled Failure

**Step 1 — Weaken the artifact, then reconfigure the role** — back up your corrected file, overwrite it with the starter (no `VALID UNTIL`), then push it to Vault:

```bash
cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql.bak"
cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/starter/database-role.sql" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/reconfigure-role.sh"
```

<details>
<summary>The raw commands the script runs</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql" "$(docker compose ps -q vault)":/tmp/database-role.sql
docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql" "$(docker compose ps -q vault)":/tmp/revocation-statements.sql
docker exec -u 0 "$(docker compose ps -q vault)" chmod 644 /tmp/database-role.sql /tmp/revocation-statements.sql
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/roles/app-readonly \
  db_name=appdb \
  creation_statements=@/tmp/database-role.sql \
  revocation_statements=@/tmp/revocation-statements.sql \
  default_ttl=10m max_ttl=1h
```

</details>

**Step 2 — Mint a fresh credential and prove `rolvaliduntil` is unset:**

```bash
BROKEN_USER="$(bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/mint-dynamic-creds.sh" /tmp/broken-creds.json)"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/check-role-expiry.sh" "$BROKEN_USER"
```

<details>
<summary>The raw commands the scripts run</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault read -format=json database/creds/app-readonly \
  > /tmp/broken-creds.json
BROKEN_USER="$(python3 -c "import json;print(json.load(open('/tmp/broken-creds.json'))['data']['username'])")"
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password")"
docker exec -e PGPASSWORD="$DB_ROOT_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U postgres -d appdb -Atqc \
  "SELECT rolname, rolvaliduntil FROM pg_roles WHERE rolname = '$BROKEN_USER'"
```

</details>

Expected: the role row prints with an **empty** `rolvaliduntil` — PostgreSQL will never expire it.

**Step 3 — Run the positive grader — Task 1 must fail:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/validation/verify.py" --target practice
```

Expected: `[FAIL] Task 1` — `rolvaliduntil` evidence is missing. Restore the corrected role in §11 before continuing.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore your corrected file and reconfigure the role:**

```bash
mv "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql.bak" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/reconfigure-role.sh"
```

**Step 2 — Issue a fresh lease and repeat the lifecycle check** (SELECT succeeds, INSERT denied, `rolvaliduntil` set, revoke removes the role):

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/read-dynamic-creds.sh"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/revoke-lease.sh"
python3 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/validation/verify.py" --target practice
```

**Step 3 — If it still fails, diagnose by symptom:**

- If Vault cannot connect to PostgreSQL, inspect the shared Docker network and resolve `lab-pg` from the Vault container. Do not replace the hostname with `127.0.0.1`.
- If the generated user can write, inspect `creation_statements` and ensure the grant is SELECT-only.
- If the user remains after revoke, inspect the configured `revocation_statements`, the lease ID used and the Vault database plugin logs.

## 12. EXPLAIN — Engineering Reasoning

Explain the separation of responsibilities: Vault controls issuance and lease state; PostgreSQL enforces account expiry and authorization; the revocation statement removes the database identity. Discuss the residual risk of a Vault outage and why database-side expiry matters.

## 13. CHALLENGE — Independent Engineering

Add a PostgreSQL audit table and a carefully tested revocation procedure. Evaluate the ordering and failure semantics: audit evidence must not cause a failed DROP ROLE to be reported as successful. Then restrict the Vault policy so the application identity can read only `database/creds/app-readonly`.

## 14. SOLUTION — Reference Implementation

- `solution/database-role.sql`: complete SELECT-only role template with `VALID UNTIL`.
- `solution/revocation-statements.sql`: removes grants and owned objects before dropping the generated role.
- `solution/revocation-statements.sql`: removes granted dependencies before dropping the role.
- `solution/dynamic-creds.json`: redacted schema illustration only.
- `solution/dynamic-creds-summary.json`: sanitized lease metadata.
- `solution/revoke-evidence.txt`: sanitized revocation result.

The solution contains no live credentials. Real lease IDs and passwords must never be committed.

## 15. CLEANUP

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/cleanup.sh"
```

<details>
<summary>The raw commands the script runs</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault secrets disable database || true
cd ../..
docker rm -f lab-pg vault-api
rm -f "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password" \
  "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/dynamic-creds.json"
# Stop the shared Vault sandbox only when no other Module 01 lab is using it.
```

</details>

## 16. Evidence Checklist

- [ ] `practice/database-role.sql` — Vault templates, `VALID UNTIL`, SELECT-only grant.
- [ ] `practice/revocation-statements.sql` — `DROP OWNED BY` then `DROP ROLE`.
- [ ] `practice/dynamic-creds-summary.json` — generated prefix, lease present, positive TTL, no password stored.
- [ ] `practice/dynamic-creds.json` — local-only, ignored by Git, removed after the lab.
- [ ] `practice/revoke-evidence.txt` — revoke succeeded, authentication denied, role removed.
- [ ] `practice/api/app.py` + `practice/api-evidence.json` — dynamic `db_user` + lease from the live `/accounts` response.
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 7/7 PASS`.

## 17. Troubleshooting

- **Connection refused:** Vault-side `connection_url` must use `lab-pg:5432`; both containers must share the same Docker network.
- **PostgreSQL not ready:** wait for `pg_isready`; check the mounted initialization SQL and container logs.
- **Role creation fails:** inspect the Vault database plugin error and confirm the admin account can create roles and grant SELECT.
- **Expired or stale lease:** issue a new credential; never reuse a revoked password.
- **Role remains after revoke:** verify the lease ID and `revocation_statements`; run `DROP OWNED BY` before `DROP ROLE`, then query `pg_roles` as the administrative user. PostgreSQL rejects dropping roles while grants or owned objects still depend on them.
- **API `/accounts` returns 502:** read the JSON `error` — `HTTP 404` on `database/creds` means the role isn't minted (Task 3); `Postgres connect failed` means `lab-pg` is down (Task 2). `run-api.sh` pre-checks both and fails early.
- **API `vault`/`lab-pg` unresolvable or refused:** the `vault-api` container must join Vault's compose network (`--network "$VAULT_NETWORK"`); check `docker logs vault-api` and that `VAULT_ADDR=http://vault:8200` (container DNS), not `127.0.0.1`.
- **Raw credential accidentally staged:** remove it from the index and rotate/revoke the lease immediately. Deleting the working-tree file alone does not remove it from Git history.

## 18. GitHub-Hosted VM Validation

Dedicated workflow: `.github/workflows/l01-04-dynamic-secrets-github-vm.yml`.

G2 is pending until the workflow completes. The workflow starts pinned Vault and PostgreSQL images on a private Docker network; verifies dynamic issuance, database-side expiry, SELECT allowed/INSERT denied, lease revocation and role deletion; runs positive/negative grader controls; and uploads only sanitized evidence. It never archives the raw dynamic credential response.

G3 clean Ubuntu/Windows workstation profiles remain **NOT RUN**.

## Definition of Done

A dynamic credential is issued and used; PostgreSQL expiry is verified; write access is denied; lease revocation deletes the role and prevents authentication; sanitized evidence passes the 4/4 grader; all local credentials and containers are removed.
