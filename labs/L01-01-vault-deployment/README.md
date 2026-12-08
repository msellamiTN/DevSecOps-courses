# L01-01 — Deploy Vault in an Isolated Lab

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Foundation · **Target duration:** 75 minutes

## 1. Business Scenario

SecureBank's engineering team needs a central secrets service for local development. Before integrating applications, the platform engineer must deploy an isolated Vault instance, understand its lifecycle and prove that the API is reachable only through the local workstation.

> **Release project — Phase 1/5 — Secrets at runtime.** The API needs a DB credential, but policy forbids secrets in source, image layers or logs — so SecureBank runs Vault. **In:** a proven workstation (Phase 0). **Out:** a healthy dev Vault bound to loopback + `compose-check.txt`, `vault-status.txt`. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Launch a disposable Vault development server with Docker Compose, inspect its health and runtime properties, and document why this environment must never be used as a production deployment.

> **You will produce:** `practice/compose-check.txt` (loopback binding proof), `practice/vault-status.txt` (service health, no token), `practice/validation-evidence.txt` (grader output).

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

Shared environment: `labs/module-01-vault`/`

Important files:
- `compose.yaml`
- `scripts/start.sh`
- `scripts/cleanup.sh`
- `.env.example`

The actual `.env` is generated locally and ignored by Git. It contains a random development-only root token and is created with restrictive permissions.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Op as Operator
    participant CP as docker compose
    participant V as Vault (dev)
    participant API as Vault API :8200
    Op->>CP: scripts/start.sh
    CP->>V: start vault container
    V->>V: init + auto-unseal (dev mode)
    Op->>API: GET /v1/sys/health
    API-->>Op: sealed=false, initialized=true
```

Vault centralizes access to secrets through authenticated API requests and policy evaluation. A production deployment requires a carefully designed storage backend, seal mechanism, TLS, authentication, audit, availability, backup, recovery and operational controls.

This lab deliberately uses development mode to minimize setup friction. It is not a production architecture:
- storage is in memory and disappears when the container stops;
- development initialization and unseal are automatic;
- the root token is a bootstrap convenience;
- no production TLS, HA, durable storage or audit configuration is provided.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Create your practice branch and start Vault

- **Working directory:** repository root, then `labs/module-01-vault`/`
- **Target file:** `labs/L01-01-vault-deployment/practice/compose-check.txt` (create)

1. Create a practice branch and workspace:

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
   git checkout main && git pull   # sync the latest course content
   git switch -c practice/L01-01 2>/dev/null || git switch practice/L01-01   # create or reuse your branch
   git merge main --no-edit   # carry the latest fixes onto it
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice"
   ```

2. Start the isolated Vault container and save the resolved Compose configuration:

   ```bash
   cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"   # anchored — works from any directory
   bash ./scripts/start.sh
   docker compose config > "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/compose-check.txt"
   ```

3. **Verify Task 1:** Confirm `127.0.0.1:8200` loopback binding:

   ```bash
   grep -n "127.0.0.1" "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/compose-check.txt"
   ```

4. **Launch the Portainer web UI for stack visibility.** `start.sh` also started the `data2ai-portainer` container (service defined in `compose.yaml`):

   ```bash
   docker compose ps portainer   # must show "running"
   docker logs data2ai-portainer 2>&1 | grep setup_token   # required at first login
   hostname -I | cut -d' ' -f1   # VM IP for host-browser access
   ```

   In a browser open **`https://localhost:9443`** from inside the VM, or **`https://<vm-ip>:9443`** from the host (IP shown by the command above; self-signed cert — accept the warning). Live `localhost` alternative with no reload: `vagrant ssh devsec -- -L 9443:localhost:9443`. On the first visit, paste the `setup_token` printed by the command above, then create the local admin password. Then **Home → local** lists `data2ai-vault-lab`: click it for live state, logs, and stats. Keep this tab — every later lab's containers appear here too.

### Task 2 — Inspect Vault health, status, and `.env` isolation

- **Working directory:** `labs/module-01-vault`/`
- **Target file:** `labs/L01-01-vault-deployment/practice/vault-status.txt` (create)

1. Capture Vault status, container state, and `.env` ignore proof (do not copy `.env` contents):

   ```bash
   {
     docker compose ps
     docker compose exec -T vault vault status
     git check-ignore -v .env
   } > "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/vault-status.txt"
   ```

2. Inspect the API health endpoint from the host:

   ```bash
   curl -i http://127.0.0.1:8200/v1/sys/health
   ```

<details>
<summary>Hint — Redacting tokens from logs</summary>

Vault development mode can emit the initial root token in startup output. Never publish container logs or copy `VAULT_DEV_ROOT_TOKEN_ID` into notes, chat, or Git.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why does binding Vault to `127.0.0.1` matter on a shared or remote VM?
2. Which evidence proves the dev root token did *not* leak into your report?

Run the local grader from the repository root:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — compose-check.txt verifies loopback 127.0.0.1:8200 binding
[PASS] Task 1 — compose-check.txt has no leaked root token
[PASS] Task 2 — vault-status.txt confirms initialized=true, sealed=false, and .env ignored
[PASS] Task 2 — vault-status.txt has no leaked root token
LAB SCORE: 4/4 PASS
```

## 10. BREAK — Controlled Failure

**Step 1 — Stop the Vault service:**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose stop vault
```

**Step 2 — Prove the service is down (two signals):**

```bash
docker compose exec -T vault vault status; echo "exit=$?"
curl -s -o /dev/null -w "health -> %{http_code}\n" http://127.0.0.1:8200/v1/sys/health || true
```

Expected: `curl` reports `000`/connection refused and the exec fails — a stopped *service*, not an authentication or policy failure. Record the symptom difference.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restart the service:**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose start vault
docker compose ps
```

**Step 2 — Confirm Vault answers again:**

```bash
docker compose exec -T vault vault status
curl -s -o /dev/null -w "health -> %{http_code}\n" http://127.0.0.1:8200/v1/sys/health
```

Expected: `vault status` prints the seal table and health returns `200`.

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

From `labs/module-01-vault`/`:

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

### Recorded run — 2026-12-08 (M2I-VM verbatim)

**PASS — grader 4/4 on commit `dbbc604`.** M2i Guacamole guest `devsec` (Ubuntu 24.04, docker.io Engine 29.1.3), `practice/L01-01` branch at `origin/main`. README commands run verbatim: `scripts/start.sh` → Vault dev container healthy at `127.0.0.1:8200`; `docker compose config` → `practice/compose-check.txt` proves loopback binding (3 grep hits) and leaks no dev token; `vault status` + `sys/health` → `practice/vault-status.txt` confirms `initialized=true, sealed=false` and `.env` git-ignored. §10 BREAK verified: `docker compose stop vault` → exec status fails `service "vault" is not running` (exit=1) + curl `127.0.0.1:8200` connection refused (exit=7); §11 FIX: `docker compose start vault` → health `200` again. Post-run README hardening: `cd` + `../LXX` paths anchored to `git rev-parse --show-toplevel` and quoted (`a85012c`, `56c730c`) after a learner ran them from inside another lab's `practice/` dir.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 4/4 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L01-01/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

Learner deploys and inspects Vault, demonstrates a controlled service failure and recovery, explains development-mode limitations and removes all ephemeral resources.
