# Module 01 — Secrets Management Engineering with HashiCorp Vault

> **Status:** VALIDATED — GitHub-hosted Ubuntu 24.04 runtime profile passed in Academy Quality Run #47827375706; instructor/cohort release review remains open · **Target duration:** 6 hours · **Level:** Foundation / Practitioner

## 1. Mission

Engineer a secure secret lifecycle for a containerized application: provision a secrets service, define access policy, authenticate a workload, retrieve a secret at runtime, revoke its short-lived token and prove that unauthorized access is denied.

## 2. Business scenario — SecureBank

SecureBank operates a transaction API and several internal services. Database and payment integration credentials must not be embedded in source code, Docker images, deployment manifests or logs. Each workload must receive only the secrets required for its function.

The module uses synthetic records and an isolated local Vault development server. It does not use real banking data, cloud identities or production credentials.

## 3. Learning outcomes

Learners will be able to:
1. Explain Vault's architecture, API, storage, seal/unseal and authentication model.
2. Distinguish a disposable development server from a production deployment.
3. Enable and use the KV v2 secrets engine.
4. Author least-privilege ACL policies using correct KV v2 API paths.
5. Configure AppRole machine authentication with bounded SecretID and token lifetimes.
6. Integrate a containerized application with Vault at runtime.
7. Demonstrate permitted and denied operations with evidence.
8. Explain secret delivery risks, rotation, revocation and workload identity alternatives.

## 4. Architecture

```mermaid
flowchart TB
  subgraph Platform["Data2AI local training platform"]
    Admin["Lab operator"]
    Vault["Vault 2.2.2 dev server"]
    KV["KV v2 secrets"]
    Policy["ACL policy: app-read"]
    Auth["AppRole authentication"]
    App["SecureBank application"]
    Creds["Local one-use SecretID file"]
    Admin -->|bootstrap only| Vault
    Vault --> KV
    Vault --> Policy
    Vault --> Auth
    Creds -->|read-only mount| App
    App -->|RoleID + SecretID| Auth
    Auth -->|15m client token| App
    App -->|read exact path| Policy
    Policy -->|allow| KV
    Policy -.->|deny unrelated path| KV
  end
```

## 5. Security design

| Control | Training implementation | Security intent |
|---|---|---|
| Secret storage | Vault KV v2 | Centralized versioned secret storage |
| Workload authentication | AppRole | Machine authentication, separated from root administration |
| SecretID | 10-minute TTL, one use | Limit credential exposure window |
| Client token | 15-minute TTL, 1-hour maximum | Bound application access |
| ACL | Read one exact KV v2 data path | Least privilege |
| Network | Host loopback binding | Keep the lab API local |
| Credential delivery | Ignored local file, read-only mount | Keep credentials outside image layers |
| Container | Non-root, read-only root filesystem, dropped capabilities | Reduce application container privileges |
| Token lifecycle | Revoke self after retrieval | Minimize token lifetime |
| Evidence | Password/token redaction | Avoid secondary disclosure |

## 6. Important production distinction

The shared lab environment intentionally uses Vault development mode:
- in-memory storage and ephemeral state;
- automatic initialization and unseal;
- a generated development root token;
- no production TLS, HA, durable storage, audit configuration, backup or recovery design.

It is deliberately unsuitable for production. Production architecture requires a supported storage and HA design, TLS, secure seal/unseal, identity integration, audit devices, backup and restore tests, monitoring, upgrade procedures, disaster recovery and operational ownership.

AppRole is used to teach machine identity. Its SecretID delivery remains a critical trust boundary. In production, evaluate Kubernetes auth, JWT/OIDC, cloud workload identity or SPIFFE-based identity where available. If AppRole is selected, engineer response wrapping, secure delivery, rotation, revocation and monitoring.

## 7. Lesson plan

| Lesson | Focus | Target time |
|---|---|---:|
| 01.1 | Secrets threat model and Vault architecture | 45 min |
| 01.2 | Development environment and Vault lifecycle | 60 min |
| 01.3 | KV v2, versioning and policy path model | 60 min |
| 01.4 | AppRole, SecretID, client tokens and TTL | 75 min |
| 01.5 | Runtime application integration and token revocation | 75 min |
| 01.6 | Break/Fix, troubleshooting, challenge and review | 45 min |
| **Total** | | **6 hours** |

## 8. Practical labs

### L01-01 — Deploy Vault in an Isolated Lab
Deploy the pinned Vault image, inspect health and status, verify loopback binding, reproduce a controlled service failure and clean up.

[Open L01-01](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L01-01-vault-deployment)

### L01-02 — Configure KV v2, AppRole and Least-Privilege Policies
Create synthetic secrets, configure a narrowly scoped ACL policy, issue a one-use SecretID and prove allowed and denied access.

[Open L01-02](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L01-02-vault-approle-policy)

### L01-03 — Integrate a Containerized Application with Vault
Authenticate a non-root application container, retrieve a KV v2 secret at runtime, redact the value and revoke the client token.

[Open L01-03](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L01-03-vault-app-integration)

### L01-04 — Dynamic Database Secrets with TTL

Configure Vault's Database Secrets engine against PostgreSQL on a private Docker network. Issue a unique database login, verify PostgreSQL-side `VALID UNTIL`, prove SELECT-only access, revoke the lease and verify that the role is removed.

- [English learner guide](https://github.com/msellamiTN/DevSecOps-courses/blob/main/labs/L01-04-dynamic-secrets/README.md)
- [Guide en français](https://github.com/msellamiTN/DevSecOps-courses/blob/main/labs/L01-04-dynamic-secrets/README-fr.md)

The raw Vault response is a credential and must remain local, ignored by Git and excluded from CI artifacts. Only sanitized lease metadata and revocation evidence are retained.

## 9. Shared executable environment

The shared Compose environment and scripts are in [`labs/module-01-vault/`](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/module-01-vault).

Start:

```bash
cd labs/module-01-vault
bash ./scripts/start.sh
```

Configure and validate:

```bash
bash ./scripts/configure-approle.sh
bash ./scripts/validate-approle.sh
```

Run the application:

```bash
docker compose --profile application build app
docker compose --profile application run --rm app
```

Cleanup:

```bash
bash ./scripts/cleanup.sh
```

## 10. Assessment and evidence

| Assessment | Evidence |
|---|---|
| Architecture understanding | Learner explains trust boundaries and dev/prod differences |
| Vault deployment | Health, status and loopback binding |
| Policy engineering | Policy file and positive/negative access tests |
| Workload authentication | AppRole login evidence without token disclosure |
| Runtime integration | Application output with redacted password |
| Token lifecycle | Self-revocation evidence |
| Break/Fix | Root cause, repair and retest |
| Challenge | Independent role/policy design with negative tests |

## 11. Knowledge check

1. What is the difference between a SecretID and a Vault client token?
2. Why does a KV v2 read policy use `secret/data/...`?
3. Why is a root token not an application credential?
4. What does a one-use SecretID protect against, and what does it not protect against?
5. Does a valid Vault token imply access to every mounted secret?
6. Why should the application revoke its token after the required operation?
7. Which production controls are absent from this development-mode lab?

## 12. Definition of Done

**Validation evidence (2026-12-05):** GitHub Actions completed the full module workflow on its Ubuntu Linux reference runner. The run validated Vault deployment, stop/recovery, KV v2, AppRole, positive/negative authorization, policy Break/Fix, invalid SecretID rejection, runtime application retrieval, token self-revocation and cleanup. Runtime baseline: Docker Engine 29.4.2, Docker Compose v5.1.3, Vault 2.2.2 with the pinned image digest, and Python 3.12 slim pinned by digest.

**READY remains gated:** repeat the labs on clean learner workstations (Windows/WSL2 and Linux), validate local registry/network constraints, complete instructor review and independent challenge solutions, and collect pilot-cohort feedback.

## 13. Official references

- [Vault 2.x release notes](https://developer.hashicorp.com/vault/docs/updates/release-notes)
- [Vault installation](https://developer.hashicorp.com/vault/install)
- [Vault development server](https://developer.hashicorp.com/vault/docs/concepts/dev-server)
- [KV v2 secrets engine](https://developer.hashicorp.com/vault/docs/secrets/kv/kv-v2)
- [Vault policies](https://developer.hashicorp.com/vault/docs/concepts/policies)
- [AppRole authentication](https://developer.hashicorp.com/vault/docs/auth/approle)
- [Vault important changes](https://developer.hashicorp.com/vault/docs/updates/important-changes)
