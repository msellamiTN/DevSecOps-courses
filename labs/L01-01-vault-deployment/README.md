# L01-01 — Deploy Vault in an Isolated Lab

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Foundation · **Target duration:** 75 minutes

## 1. Business Scenario

SecureBank's engineering team needs a central secrets service for local development. Before integrating applications, the platform engineer must deploy an isolated Vault instance, understand its lifecycle and prove that the API is reachable only through the local workstation.

## 2. Mission

Launch a disposable Vault development server with Docker Compose, inspect its health and runtime properties, and document why this environment must never be used as a production deployment.

## 3. Learning Objectives

By the end, the learner can:
- explain Vault server, API, storage, seal and authentication at a high level;
- distinguish development mode from a production deployment;
- launch and inspect a local Vault container;
- verify that the host API binding is loopback-only;
- identify where the local development root token is stored and how it is protected;
- clean up the ephemeral environment.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart LR
  Learner[Engineer workstation] -->|127.0.0.1:8200| API[Vault API]
  subgraph Docker
    API --> Dev[Vault 2.2.2 dev server]
    Dev --> Mem[In-memory storage]
    Dev --> Auth[Development root token]
  end
  API -. no public binding .-> Internet[(External network)]
```

The Vault port is bound to `127.0.0.1`, not `0.0.0.0` on the host. The development server uses ephemeral in-memory storage and is automatically initialized and unsealed.

## 5. Prerequisites

- Git and Docker CLI.
- Docker Engine/Desktop and Docker Compose plugin.
- Bash-compatible shell.
- OpenSSL, Python 3 and curl for local token/credential handling and API checks.
- Repository cloned locally.

## 6. Starter Environment

Shared environment: `labs/module-01-vault/`

Important files:
- `compose.yaml`
- `scripts/start.sh`
- `scripts/cleanup.sh`
- `.env.example`

The actual `.env` is generated locally and ignored by Git. It contains a random development-only root token and is created with restrictive permissions.

## 7. LEARN — Context

Vault centralizes access to secrets through authenticated API requests and policy evaluation. A production deployment requires a carefully designed storage backend, seal mechanism, TLS, authentication, audit, availability, backup, recovery and operational controls.

This lab deliberately uses development mode to minimize setup friction. It is not a production architecture:
- storage is in memory and disappears when the container stops;
- development initialization and unseal are automatic;
- the root token is a bootstrap convenience;
- no production TLS, HA, durable storage or audit configuration is provided.

## 8. BUILD — Implementation

From the repository root:

```bash
cd labs/module-01-vault
bash ./scripts/start.sh
```

Inspect container state:

```bash
docker compose ps
```

Inspect Vault status:

```bash
docker compose exec -T vault vault status
```

Inspect the API health endpoint from the host:

```bash
curl -i http://127.0.0.1:8200/v1/sys/health
```

Vault development mode can emit the initial root token in startup output. Do not publish container logs or copy the token into notes, chat, screenshots or Git. If logs are required for diagnosis, inspect them locally and redact token values before sharing.

## 9. VALIDATE — Evidence

Expected evidence:
- Vault container is running and healthy.
- Vault status reports initialized and unsealed.
- API health endpoint responds from the host.
- Compose configuration binds the host port to `127.0.0.1:8200`.
- `.env` exists locally and has restrictive permissions.
- `.env` is not tracked by Git.

Useful checks:

```bash
docker compose ps
docker compose exec -T vault vault status
git status --short
git check-ignore -v .env
```

Do not submit the contents of `.env`.

## 10. BREAK — Controlled Failure

Stop the Vault service:

```bash
docker compose stop vault
```

Repeat the status check and host health request. Record the symptoms and distinguish a stopped service from an authentication or policy failure.

## 11. FIX — Diagnosis and Remediation

Restart the service:

```bash
docker compose start vault
docker compose ps
docker compose exec -T vault vault status
```

Use the troubleshooting chain:

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

## 12. EXPLAIN — Engineering Reasoning

1. Why does a development server not provide production-grade durability?
2. What does initialized mean, and what does unsealed mean?
3. Why is a root token unsuitable for application authentication?
4. What risk is reduced by binding the host port to loopback?
5. Which additional controls would be mandatory for a production Vault service?

## 13. CHALLENGE — Independent Engineering

Adapt the Compose health check to expose a clear unhealthy state when Vault is stopped. Demonstrate the transition from healthy to unhealthy and back to healthy. Do not widen the host port binding.

Acceptance criteria:
- the health check uses Vault's own status endpoint or CLI;
- failure is observable through `docker compose ps`;
- recovery is observable after restart;
- no root token is printed or committed.

## 14. SOLUTION — Reference Implementation

The shared reference implementation is in `labs/module-01-vault/compose.yaml` and `scripts/start.sh`. The independent challenge implementation remains instructor-owned.

## 15. CLEANUP

From `labs/module-01-vault/`:

```bash
bash ./scripts/cleanup.sh
```

This removes the container, generated root token and local AppRole credentials.

## 16. Evidence Checklist

- [ ] Vault container started.
- [ ] Initialized and unsealed status captured without secrets.
- [ ] Loopback binding verified.
- [ ] `.env` ignored by Git.
- [ ] Controlled stop/restart reproduced.
- [ ] Challenge completed.
- [ ] Cleanup verified.

## 17. Troubleshooting

| Symptom | Evidence | Likely cause | Action |
|---|---|---|---|
| Docker daemon unavailable | `docker info` fails | Docker Engine stopped | Start Docker Desktop/Engine |
| Port already allocated | Compose reports bind error | Another process uses 8200 | Identify process; stop it or adjust the lab port mapping |
| Vault unhealthy | `docker compose logs vault` | Startup or configuration issue | Inspect logs; do not disable health checks |
| API unreachable | curl connection failure | Container stopped or port mapping issue | Inspect Compose state and loopback binding |
| Permission issue on .env | file access denied | restrictive file permissions | Keep 0600; do not broaden access unnecessarily |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

## Definition of Done

Learner deploys and inspects Vault, demonstrates a controlled service failure and recovery, explains development-mode limitations and removes all ephemeral resources.
