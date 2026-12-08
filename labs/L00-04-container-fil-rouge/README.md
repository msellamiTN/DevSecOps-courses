# L00-04 — The Fil-Rouge App in a Non-Root Container

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** VALIDATED — GitHub-hosted Ubuntu 24.04 (G2) + WS-WIN11-HYPERV-VAGRANT (5/5) · Foundation · 90 minutes

## 1. Business Scenario
SecureBank's release candidate will live or die in containers — so your first hands-on artifact is the course's fil-rouge app (`d2-app`) running in a container *without root*, the same minimum bar the hardened `securebank-api` image must clear in module 02.

> **Release project — Phase 0/5 — Foundations.** Workstation proven, repo secured — now run the app's first container correctly so later phases inherit the right defaults. **In:** `starter/app.py` + insecure Dockerfile. **Out:** non-root image + `run-evidence.txt` — the pattern L02-02 hardens further. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Containerize the fil-rouge app, run it as a non-root user, prove the endpoint answers, and clean up — capturing every step as evidence.

> **You will produce:** `practice/Dockerfile` (non-root, healthcheck), `practice/run-evidence.txt` (build → run → uid → health → rm).

> **Depends on:** L00-01 (Docker). Feeds: L02-02 applies this exact pattern to the real SecureBank image.

## 3. Learning Objectives
- Write a minimal Dockerfile for a service app (base pin, USER, EXPOSE, HEALTHCHECK).
- Run a container and verify its runtime identity with `docker exec id`.
- Prove the service answers on `/health` and the container reports `healthy`.
- Clean up every run (`docker rm -f`) — state hygiene is part of the control.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  App[starter/app.py<br/>HTTP :8080 /health] --> DF[Dockerfile:<br/>base + USER + EXPOSE + HEALTHCHECK]
  DF --> Build[docker build -t d2-app]
  Build --> Run[docker run -d -p 8080]
  Run --> Id[docker exec id<br/>uid!=0]
  Run --> Curl[curl /health → ok]
  Run --> Rm[docker rm -f]
```
A container's default identity is root — the trust boundary is whether your image *explicitly* downgrades it before the process starts.

## 5. Prerequisites
Docker Engine + CLI working (L00-01). Pull `python:3.12-slim` once for the base.

## 6. Starter Environment
- `starter/app.py`: a ~25-line HTTP server exposing `/` and `/health` on :8080.
- `starter/Dockerfile`: works but runs as root with no healthcheck — your job is to fix it.
- `solution/`: hardened Dockerfile + example run-evidence.

## 7. LEARN — Context
`USER` is not optional hardening: a root-in-container process that escapes gets root-equivalent capabilities on the host's kernel interface. `HEALTHCHECK` makes "is it alive" observable by the engine, not just by you. Pinning the base by digest (L02-02 does this fully) guarantees the base you audited is the base you run.

> **Deck variant (lab 00.3):** this is the deck's "Application fil rouge en conteneur" (1,5 h) — `d2-app`/`d2-notes` is SecureBank's fil-rouge counterpart; the deck's non-root check is `docker rm -f d2-app` + `id`.

## 8. BUILD — Step-by-Step Tasks

**Docker access gate — run this first.** Every task shells out to the Docker daemon; a `permission denied` on `docker ps` stops everything downstream. If it fails:

```bash
docker ps    # must answer WITHOUT sudo — permission denied? run the block below
sudo groupadd -f docker
sudo usermod -aG docker "$USER"
sudo service docker restart
newgrp docker    # reload group membership in THIS shell — or log out/in
```

### Task 1 — Stage the app and Dockerfile

- **Working directory:** `labs/L00-04-container-fil-rouge/practice`
- **Target files:** `practice/Dockerfile`, `practice/app.py`

```bash
git checkout -b practice/L00-04   # run all lab commands from anywhere inside the repo —
                                  # cd lines below anchor to the repo root via git rev-parse
cp "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/starter/app.py" \
   "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/starter/Dockerfile" \
   "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice/"
```

### Task 2 — Harden the Dockerfile: non-root, EXPOSE, HEALTHCHECK

- **Target file:** `practice/Dockerfile`

Add a dedicated user (`useradd -u 10001`), `USER 10001`, `EXPOSE 8080`, and a `HEALTHCHECK` hitting `/health`. Optionally pin the base by digest (see L02-02 for the pin workflow).

??? tip "Why a numeric UID?"
    Kubernetes `runAsNonRoot` verifies a *numeric* UID. `USER app` (a name) doesn't satisfy admission policies; `USER 10001` does.

### Task 3 — Build, run, prove identity + health

- **Target file:** `practice/run-evidence.txt`

```bash
cd "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice"
docker build -t d2-app:local .
docker run -d --name d2-app -p 8080:8080 d2-app:local
{ docker exec d2-app id; curl -s http://127.0.0.1:8080/health; echo;
  docker inspect -f '{{.State.Health.Status}}' d2-app; } | tee run-evidence.txt
```

Expect `uid=10001` — not `uid=0` — and `{"status":"ok"}` / `healthy`.

### Task 4 — Clean up and capture it

- **Target file:** `practice/run-evidence.txt`

```bash
(set -x; docker rm -f d2-app) 2>&1 | tee -a "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice/run-evidence.txt"
```

??? tip "Why `set -x`?"
    `docker rm` prints only the container name — the *command* never reaches the evidence file. `set -x` echoes each command (`+ docker rm -f d2-app`), which is what a reviewer needs to replay the run.

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/validation/verify.py" --target "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice" | tee "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why must the UID be numeric for K8s `runAsNonRoot` to accept it?
2. What does HEALTHCHECK change operationally vs. just curling manually?

## 10. BREAK — Controlled Failure
```bash
R="$(git rev-parse --show-toplevel)"
# Revert to the starter Dockerfile (root, no healthcheck):
cp "$R/labs/L00-04-container-fil-rouge/starter/Dockerfile" "$R/labs/L00-04-container-fil-rouge/practice/Dockerfile"
python3 "$R/labs/L00-04-container-fil-rouge/validation/verify.py" --target "$R/labs/L00-04-container-fil-rouge/practice"   # expect FAIL on Task 2
# And observe the runtime symptom:
docker build -t d2-app:bad "$R/labs/L00-04-container-fil-rouge/starter" && docker run --rm d2-app:bad id   # uid=0(root)
```

## 11. FIX — Diagnosis and Remediation
Restore your hardened Dockerfile, rebuild, re-run the evidence commands, confirm 5/5. The runtime symptom to recognize: `docker exec <c> id` returning `uid=0`.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why is "it works" not evidence of a secure container? Which of your Dockerfile lines map to which container runtime guarantees?

## 13. CHALLENGE — Independent Engineering
Re-run the hardened image with defense-in-depth flags: `--read-only --cap-drop ALL --security-opt no-new-privileges` — and note which of these the L02-02 lab makes mandatory.

## 14. SOLUTION — Reference Implementation
`solution/Dockerfile` uses the same digest-pinned base as L02-02's solution; `solution/run-evidence.txt` shows the marker lines the grader matches.

## 15. CLEANUP
```bash
docker rm -f d2-app 2>/dev/null; docker rmi d2-app:local d2-app:bad 2>/dev/null || true
```

## 16. Evidence Checklist
- [ ] `practice/Dockerfile` — non-root USER, EXPOSE, HEALTHCHECK
- [ ] `practice/run-evidence.txt` — uid≠0, healthy endpoint, `docker rm`
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *HEALTHCHECK stays `starting`*: give it a few seconds or add `--start-period`; also confirm the app listens on `0.0.0.0`, not `127.0.0.1`.
- *`id` shows root*: the `USER` line must come after any `RUN` that needs root, and before `CMD`.

## 18. GitHub-Hosted VM Validation
**GitHub-hosted runtime evidence:** [Run #2 — L00-04 GitHub VM validation](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934924578) — PASS on `ubuntu-24.04`. The run proves the starter executes as root, the solution executes as UID 10001, `/health` returns `{"status":"ok"}`, Docker reports `healthy`, read-only rootfs/capability drop/no-new-privileges are active, cleanup succeeds, and the grader accepts hardened practice 5/5 while rejecting the insecure starter (1/5). Clean Ubuntu/Windows workstation VM profiles remain **NOT RUN**.

**Recorded run — 2026-12-08 (M2I-VM verbatim): PASS — grader 5/5 on commit `b1f0378`.** M2i Guacamole guest `devsec`, `practice/L00-04` branch at `origin/main`. README commands run verbatim: starter staged, Dockerfile hardened (`USER 10001`, `EXPOSE 8080`, `HEALTHCHECK` per §14 solution), `docker build -t d2-app:local`, `docker run -d -p 8080:8080` → `uid=10001(app)`, `{"status":"ok"}`, `healthy` teed to `run-evidence.txt`, `(set -x; docker rm -f)` appended. §10 BREAK verified: starter revert → 3/5 FAIL (Task 2 ×2), `docker run --rm d2-app:bad id` → `uid=0(root)`. §11 FIX → 5/5 restored.

**Recorded run — 2026-12-07 (WS-WIN11-HYPERV-VAGRANT): PASS — grader 5/5 PASS on commit `47f652b`.** M2i formateur host, guest `devsec` (Ubuntu 24.04, docker.io Engine 29.1.3). Full learner path in-guest: Dockerfile build (`python:3.12-slim`, `USER 10001`, HEALTHCHECK), non-root runtime evidence, `/health` endpoint, `(set -x; docker rm -f)` cleanup capture. First-run defects found+fixed: Task-4 evidence needed the literal `docker rm` command text (`set -x` pattern added); cwd-anchored paths. Substitutes for WSL2 profile per `docs/real-environment-validation.md` G3.

## Definition of Done
Container runs as non-root, health endpoint verified, cleanup captured, grader 5/5.
