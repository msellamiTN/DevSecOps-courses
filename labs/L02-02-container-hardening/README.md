# L02-02 — Harden the SecureBank Container

> **Status:** BUILDING (CI passed; VM not run) · **Practitioner** · **150 minutes**

## Business Scenario and Mission

The SecureBank API image uses a broad base, elevated identity and unnecessary build tools. Inspect and harden the starter Dockerfile. Build a non-root runtime image, reduce attack surface and validate operation under restricted runtime settings.

## Learning Objectives

- Identify Dockerfile and image-layer risks.
- Apply multi-stage builds where useful.
- Set a dedicated non-root UID/GID.
- Minimize packages and writable paths.
- Validate runtime behavior, not only Dockerfile syntax.

## Architecture

```mermaid
flowchart LR
  Source[Application source] --> Builder[Build stage]
  Builder --> Artifact[Application artifact]
  Runtime[Minimal runtime base] --> Final[Final image]
  Artifact --> Final
  Final --> Scan[Trivy scan]
  Final --> Run[Restricted runtime]
  Run --> Test[Health and identity tests]
```

## Prerequisites

Docker Engine, Trivy pinned by the course toolchain, Python 3.12 and L02-01.

## LEARN

Use supported minimal bases, digest pinning, multi-stage builds, non-root users, explicit writable paths and health checks. Keep secrets out of build args, environment variables and image layers. Non-root alone is not sufficient: consider capabilities, seccomp/AppArmor, network exposure, writable mounts and kernel attack surface.

## BUILD

Inspect and build the intentionally weak starter:

```bash
cat labs/L02-02-container-hardening/starter/Dockerfile
docker build -t securebank-api:starter labs/L02-02-container-hardening/starter
```

Review the instructor reference at `solution/Dockerfile` only after completing your own implementation. Required properties:
- explicit reproducible base-image pinning strategy;
- dedicated non-root UID/GID;
- no compiler/package manager in runtime unless justified;
- no embedded credentials;
- explicit workdir and entrypoint;
- only narrowly scoped writable paths.

## VALIDATE

```bash
docker build -t securebank-api:hardened -f labs/L02-02-container-hardening/solution/Dockerfile labs/L02-02-container-hardening/starter
docker image inspect securebank-api:hardened --format '{{.Config.User}}'
docker run --rm --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m --cap-drop ALL --security-opt no-new-privileges:true -p 127.0.0.1:8080:8080 securebank-api:hardened
```

In another terminal: `curl --fail http://127.0.0.1:8080/health`.

Record effective UID, image digest, health response and Trivy report. Add a writable mount only when the app demonstrably needs it.

## BREAK

Reintroduce one weakness at a time: remove non-root user, require root filesystem writes, add an unnecessary package or add a broad capability. Capture which validation detects each regression.

## FIX

Restore hardened settings, explain the property each change restores and prove functional behavior remains correct.

## EXPLAIN

Discuss digest pinning vs tags, base-image update cadence, multi-stage trade-offs, non-root identity, read-only filesystem vs persistent data, and why static and runtime checks are both needed.

## CHALLENGE

Harden a second local service: non-root, no embedded secrets, read-only root filesystem, dropped capabilities unless justified, health check, reproducible image identity and documented update policy. Submit Dockerfile, digest, scan report and runtime evidence.

## SOLUTION

Instructor reference Dockerfile and rationale are maintained separately.

## CLEANUP

Stop the container with Ctrl+C, then run `docker image rm securebank-api:starter securebank-api:hardened`.

## Evidence Checklist

- [ ] Starter risk review and hardened Dockerfile.
- [ ] Non-root runtime identity.
- [ ] Read-only runtime and health validation.
- [ ] Image digest and Trivy report.
- [ ] Break/Fix evidence and cleanup.

## Troubleshooting

| Symptom | Likely cause | Response |
|---|---|---|
| Permission denied | App writes to root-owned path | Identify exact path; use dedicated writable mount |
| Health check fails | Wrong port/path or app not ready | Inspect process and logs without exposing secrets |
| Read-only error | App writes outside tmpfs/volume | Make writes explicit and narrow |
| Non-reproducible build | Mutable tag or unpinned dependency | Pin inputs and record provenance |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

## Definition of Done

Final image runs non-root under restricted runtime settings, passes functional health validation and has evidence-backed hardening rationale.
