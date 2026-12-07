# L01-03 — Integrate a Containerized Application with Vault

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Practitioner · **Target duration:** 105 minutes

## 1. Business Scenario

SecureBank's transaction API needs a database credential at runtime. The platform team prohibits secrets in source code, container layers, committed environment files and application logs.

## 2. Mission

Run a minimal containerized application that authenticates to Vault using AppRole, retrieves a KV v2 database record at runtime, and proves that the password is not displayed in application output.

## 3. Learning Objectives

- Explain the difference between build-time and runtime secrets.
- Authenticate an application through AppRole.
- Retrieve a KV v2 secret using the Vault HTTP API.
- Keep application credentials outside the image and mount them read-only.
- Run the application with a non-root identity and reduced container privileges.
- Explain the limitations of a file-delivered SecretID and propose a production workload identity alternative.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart LR
  Creds[Local AppRole credential files] -->|read-only mount| App[SecureBank Python container]
  App -->|AppRole login| Vault[Vault API]
  Vault -->|short-lived token| App
  App -->|KV v2 read| Vault
  Vault -->|username + password| App
  App -->|redacted output only| Evidence[Lab evidence]
```

The root token is not mounted into the application container. The application receives only its RoleID and one-use SecretID.

## 5. Prerequisites

- L01-01 and L01-02 completed.
- Vault container is running.
- `.app-credentials/role_id` and `.app-credentials/secret_id` exist.
- Docker BuildKit / Docker Compose plugin available.

## 6. Starter Environment

- `labs/module-01-vault/app/Dockerfile`
- `labs/module-01-vault/app/app.py`
- `labs/module-01-vault/compose.yaml`

The Python sample uses only the standard library. The image defaults to UID/GID 10001. Compose overrides this with the non-root host UID/GID recorded in the ignored `.env` file so mounted credential files remain readable without broadening their permissions. The container still uses a read-only filesystem, dropped Linux capabilities, no-new-privileges and a small temporary filesystem.

## 7. LEARN — Context

A secret should be retrieved at runtime through an authenticated and authorized channel. Building a secret into an image makes it available to anyone who can inspect image layers or build metadata. Passing secrets through command-line arguments or logs can also expose them.

AppRole is used here to teach machine authentication. In production, prefer an identity-native mechanism such as Kubernetes auth, JWT/OIDC or cloud workload identity where appropriate. If AppRole is used, SecretID delivery, wrapping, storage, renewal and revocation must be engineered explicitly.

## 8. BUILD — Implementation

From `labs/module-01-vault/`:

```bash
docker compose --profile application build app
docker compose --profile application run --rm app
```

The application:
1. reads RoleID and SecretID from read-only mounted files;
2. authenticates at `/v1/auth/approle/login`;
3. receives a short-lived client token;
4. reads `secret/data/securebank/db`;
5. validates required fields;
6. prints the username and redacts the password.

The SecretID is configured for one use. After the application authenticates successfully, that SecretID cannot be reused. To repeat the exercise, run `bash ./scripts/configure-approle.sh` to rotate the local SecretID, then rerun the application.

## 9. VALIDATE — Evidence

Expected output:

```text
APPROLE_LOGIN: PASS
KV_V2_READ: PASS
TOKEN_REVOKE: PASS
Database username: app_reader
Database password: [REDACTED]
```

Additional checks:
- inspect the image configuration and confirm non-root execution;
- inspect Compose configuration and confirm the credentials mount is read-only;
- verify the root token is not present in the application environment;
- verify the application does not print the password or client token.

## 10. BREAK — Controlled Failure

Temporarily rename the local `secret_id` file or provide an invalid SecretID in an isolated copy of the credential directory. Run the application and capture the authentication failure.

Do not print or paste the real SecretID into the terminal transcript or evidence.

## 11. FIX — Diagnosis and Remediation

Restore credentials by rerunning:

```bash
bash ./scripts/configure-approle.sh
docker compose --profile application run --rm app
```

Use the troubleshooting chain and explain whether the failure occurred before authentication, during authentication or during secret authorization.

## 12. EXPLAIN — Engineering Reasoning

1. Why is a read-only mount preferable to copying credentials into the image?
2. Why does the application not need the root token?
3. What risks remain when a SecretID is delivered as a local file?
4. Why is redacting the password from logs necessary but not sufficient?
5. How would Kubernetes auth or cloud workload identity change the bootstrap process?

## 13. CHALLENGE — Independent Engineering

Modify the sample application to retrieve a second, separately authorized configuration value without printing its value. Prove that an identity without the required policy cannot retrieve it.

Acceptance criteria:
- no secret in source, Dockerfile, image build arguments or logs;
- no root token in application environment;
- minimum required policy capabilities;
- negative authorization test;
- redacted evidence and documented residual risk.

## 14. SOLUTION — Reference Implementation

The baseline application and Dockerfile are in `labs/module-01-vault/app/`. The independent challenge solution is instructor-owned.

## 15. CLEANUP

From `labs/module-01-vault/`:

```bash
bash ./scripts/cleanup.sh
```

The script attempts to revoke the local SecretID, removes containers, and deletes local credentials and the generated development token.

## 16. Evidence Checklist

- [ ] Application image built.
- [ ] Runtime AppRole login succeeded.
- [ ] KV v2 read succeeded.
- [ ] Password and token were not printed.
- [ ] Non-root and read-only controls inspected.
- [ ] Controlled authentication failure reproduced.
- [ ] Independent challenge completed.
- [ ] Cleanup verified.

## 17. Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| Application cannot reach Vault | Service name or container network issue | Use `http://vault:8200` inside the Compose network |
| AppRole login rejected | SecretID missing, expired or already consumed | Reconfigure AppRole to generate a new one-use SecretID |
| KV read denied | Policy does not grant the requested path | Inspect the KV v2 data path and policy |
| Credential file permission denied | Mount or file mode issue | Check local directory/file permissions and read-only mount |
| Application exits with missing fields | Wrong secret schema or KV path | Inspect the key names without printing secret values |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

## Definition of Done

Learner integrates the application with Vault, proves runtime authentication and least-privilege secret retrieval, diagnoses an authentication failure, explains residual risks and cleans up.
