# L01-04 — Dynamic Database Secrets with TTL

> **Status:** BUILDING (runtime workflow added; G2 pending; G3 clean workstation matrix not run) · Practitioner · 2 hours

## 1. Business Scenario
Static credentials leak and live forever. SecureBank's compliance rule: *no human-readable password may outlive its lease*. Vault's database secrets engine mints a unique `v-*` user per request, with an expiry baked into Postgres itself — revoke the lease and the account ceases to exist.

> **Release project — Phase 1/5 — Secrets at runtime.** AppRole authenticated the app (L01-02); now the *data-plane* credential becomes dynamic too. **In:** running Vault + a Postgres container. **Out:** `database-role.sql` + `dynamic-creds.json` + `revoke-evidence.txt` — credential lifecycle evidence. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Stand up Postgres beside Vault, enable the `database` secrets engine, define a read-only role whose `creation_statements` template the username/password *and* set `VALID UNTIL`, read a dynamic credential, and prove revocation kills it.

> **You will produce:** `practice/database-role.sql` (templated creation statements), `practice/dynamic-creds-summary.json` (sanitized lease metadata), `practice/revoke-evidence.txt` (revoke + post-revoke denial). The raw `practice/dynamic-creds.json` is local-only and ignored by Git.

> **Depends on:** L01-01 (Vault), L01-02 (policies). Feeds: the lease/evidence pattern is what the capstone's secrets control cites.

## 3. Learning Objectives
- Configure Vault's `database` secrets engine against a Postgres container.
- Write `creation_statements` using `{{name}}`, `{{password}}`, `{{expiration}}` templating.
- Read a dynamic credential and interpret `lease_id`, `lease_duration`, `v-*` username.
- Revoke a lease and verify the credential no longer authenticates.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  App[App request] -->|vault read<br/>database/creds/app-readonly| V[Vault database engine]
  V -->|CREATE ROLE v-...<br/>VALID UNTIL exp| PG[(Postgres<br/>accounts table)]
  V -->|lease_id + password| App
  App -->|psql v-user| PG
  TTL[lease expires or<br/>vault lease revoke] -->|DROP ROLE| PG
```
The secret's *lifetime* is the trust boundary — a credential minted per-request with DB-enforced expiry can't be hoarded or replayed after revocation.

## 5. Prerequisites
Docker running; Vault dev server from L01-01 (`127.0.0.1:8200`, `VAULT_TOKEN` from `.env`); `psql` client **or** a `postgres:16` image for `docker exec` psql. No internet services needed.

## 6. Starter Environment
- `fixtures/postgres-init.sql`: `accounts` demo table.
- `starter/database-role.sql`: role template **missing `VALID UNTIL '{{expiration}}'`** — credentials without it don't expire in Postgres.
- `solution/`: completed statements + redacted example evidence. Never commit a live Vault response, lease ID, or generated password.

## 7. LEARN — Context
A static `db_pass` in KV is shared, long-lived and manually rotated. A dynamic credential is per-request: Vault runs your `creation_statements` inside Postgres, returns the minted user under a `lease_id`, and Postgres's own `VALID UNTIL` guarantees expiry even if Vault forgets. `vault lease revoke` executes `revocation_statements` (default `DROP ROLE`) — the user stops existing, not just stops working.

> **Deck variant (lab 01.3):** the deck's "Secrets dynamiques" (2 h) — same flow; the deck additionally shows `vault lease renew` for extending a live lease.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Complete the role's creation_statements

- **Target file:** `practice/database-role.sql`

```bash
git checkout -b practice/L01-04
cp labs/L01-04-dynamic-secrets/starter/database-role.sql labs/L01-04-dynamic-secrets/practice/database-role.sql
# Edit: the CREATE ROLE line must become
#   CREATE ROLE "{{name}}" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}';
```

??? tip "Why VALID UNTIL?"
    `{{expiration}}` makes Postgres itself enforce expiry — a defense-in-depth layer below Vault's lease system. Without it a crashed Vault leaves live credentials behind.

### Task 2 — Stand up Postgres + wire the database engine

- **Target:** live services (evidence comes in Task 3)

```bash
docker run -d --name lab-pg -e POSTGRES_PASSWORD=rootpw -e POSTGRES_DB=appdb -p 5432:5432 postgres:16
sleep 3 && docker exec -i lab-pg psql -U postgres -d appdb < labs/L01-04-dynamic-secrets/fixtures/postgres-init.sql

export VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN=$(grep VAULT_TOKEN .env | cut -d= -f2)
vault secrets enable database
vault write database/config/appdb \
  plugin_name=postgresql-database-plugin \
  allowed_roles="app-readonly" \
  connection_url="postgresql://{{username}}:{{password}}@127.0.0.1:5432/appdb?sslmode=disable" \
  username="postgres" password="rootpw"
vault write database/roles/app-readonly db_name=appdb \
  creation_statements=@labs/L01-04-dynamic-secrets/practice/database-role.sql \
  default_ttl="1h" max_ttl="24h"
```

### Task 3 — Read a dynamic credential

- **Target file:** `practice/dynamic-creds.json`

```bash
vault read -format=json database/creds/app-readonly \
  | tee labs/L01-04-dynamic-secrets/practice/dynamic-creds.json
# Try it:  PGPASSWORD='<password>' psql -h 127.0.0.1 -U '<username>' -d appdb -c 'select * from accounts'
```

Expect `data.username` like `v-approle-app-read-…` plus `lease_id`, `lease_duration=3600`.

### Task 4 — Revoke and prove death

- **Target file:** `practice/revoke-evidence.txt`

```bash
LEASE=$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['lease_id'])")
{ vault lease revoke "$LEASE"
  docker exec lab-pg psql -U postgres -d appdb -c '\du' | grep -c 'v-approle' || echo "role gone"; } \
  | tee labs/L01-04-dynamic-secrets/practice/revoke-evidence.txt
```

## 9. VALIDATE — Automated Self-Check
```bash
python3 labs/L01-04-dynamic-secrets/validation/verify.py --target practice | tee labs/L01-04-dynamic-secrets/practice/validation-evidence.txt
```
Expect `LAB SCORE: 4/4 PASS`. The grader checks the sanitized lease summary and actual post-revoke denial evidence; it never needs the raw password or lease ID.

**Knowledge check** before running:
1. Who enforces expiry — Vault, Postgres, or both? Why both?
2. What does `lease revoke` actually execute in Postgres?

## 10. BREAK — Controlled Failure
```bash
# Keep the starter role (no VALID UNTIL) — minted users outlive their lease:
vault write database/roles/app-readonly db_name=appdb \
  creation_statements=@labs/L01-04-dynamic-secrets/starter/database-role.sql default_ttl=1h
vault read database/creds/app-readonly   # works — but the role has no Postgres-side expiry
python3 labs/L01-04-dynamic-secrets/validation/verify.py --target practice   # expect FAIL on Task 1
```

## 11. FIX — Diagnosis and Remediation
Re-`vault write` the role with your completed `database-role.sql`, mint a fresh credential, re-verify. Diagnosis habit: `\du` in Postgres shows whether `VALID UNTIL` is set on the generated role.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why is a `v-*` username observable evidence of dynamism? What threat does `VALID UNTIL` cover that `default_ttl` alone doesn't (hint: Vault unavailability at expiry time)?

## 13. CHALLENGE — Independent Engineering
Add `revocation_statements` that logs revocations to an audit table before `DROP ROLE`, then wire the AppRole from L01-02 so only the app can `read database/creds/app-readonly`.

## 14. SOLUTION — Reference Implementation
`solution/` shows the completed statements plus example creds/revoke captures (real usernames/lease ids differ every run — that's the point).

## 15. CLEANUP
```bash
vault secrets disable database; docker rm -f lab-pg
```

## 16. Evidence Checklist
- [ ] `practice/database-role.sql` — {{name}}/{{password}}/{{expiration}} + VALID UNTIL + SELECT-only
- [ ] `practice/dynamic-creds-summary.json` — v-* prefix, lease present, positive TTL, no password persisted\n- [ ] `practice/dynamic-creds.json` — local-only, ignored by Git, removed during cleanup
- [ ] `practice/revoke-evidence.txt` — revoke success + role gone
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 4/4 PASS`

## 17. Troubleshooting
- *`connection refused` on creds read*: Vault resolves PostgreSQL through Docker DNS name `lab-pg`; never use `127.0.0.1` in the Vault-side connection URL. Ensure both containers share the same network and PostgreSQL is healthy.
- *Stale role errors*: `vault write database/config/appdb …` again or `vault write -force database/rotate-root/appdb`.

## 18. GitHub-Hosted VM Validation
**GitHub-hosted runtime:** dedicated workflow `.github/workflows/l01-04-dynamic-secrets-github-vm.yml` added. G2 result: **PENDING** until the workflow completes. G3 clean Ubuntu/Windows workstation profiles: **NOT RUN**.

## Definition of Done
Role templates expire via VALID UNTIL; dynamic credential minted and exercised; lease revoked with denial proven; grader 4/4.
