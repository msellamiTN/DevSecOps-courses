# L00-01 — Workstation Readiness and Docker Preflight

> **Status:** BUILDING · **Level:** Foundation · **Duration:** 30–45 minutes (to be measured)

## 1. Business Scenario

A learner joins a DevSecOps engineering team. Before running security tooling, the team requires a reproducible workstation baseline. An undocumented or partially working environment creates misleading security results and wastes lab time.

## 2. Mission

Inspect the local workstation, prove that the required command-line tools are available, verify that the Docker daemon is reachable, and produce a readiness report.

## 3. Learning Objectives

By the end of this lab, you can:
- distinguish a Docker CLI installation from a reachable Docker daemon;
- verify Git and Docker Compose availability;
- capture environment evidence without exposing secrets;
- diagnose a missing executable or unavailable Docker service;
- explain why preflight checks precede security exercises.

## 4. Architecture

```mermaid
flowchart LR
  Learner[ Learner workstation ] --> Shell[Shell / Terminal]
  Shell --> Git[Git CLI]
  Shell --> DockerCLI[Docker CLI]
  DockerCLI --> Daemon[Docker Engine]
  Shell --> Report[Readiness evidence]
```

No cloud account, external target or production identity is required.

## 5. Prerequisites

- Windows with WSL2, Linux or macOS.
- Bash 4+ or a compatible shell.
- Git installed.
- Docker Engine or Docker Desktop with Linux containers.
- Docker Compose v2 plugin.
- Repository cloned locally.

## 6. Starter Environment

From the repository root, inspect:
- `README.md`
- `COURSE.md`
- `docs/prerequisites.md`
- `validation/preflight.sh`

Do not add credentials or personal data to the report.

## 7. LEARN — Context

A successful `docker --version` proves only that a CLI binary can be invoked. It does not prove that the daemon is running or that the current user can access it. This lab checks both the client and server sides.

## 8. BUILD — Implementation

Review `validation/preflight.sh`. Identify each prerequisite and the evidence collected. Run the script from the repository root:

```bash
bash labs/L00-01-workstation-readiness/validation/preflight.sh
```

If it reports a failure, do not bypass the check. Diagnose the underlying condition.

## 9. VALIDATE — Evidence

A successful run must show:
- Git version.
- Docker client version.
- Docker server/daemon information.
- Docker Compose version.
- Operating system and architecture.
- A final `PREFLIGHT: PASS` status.

The script exits with code 0 on success and non-zero on a failed mandatory prerequisite.

## 10. BREAK — Controlled Failure

In an isolated terminal session, make the Docker CLI unavailable by temporarily changing PATH, or stop Docker Desktop / Docker Engine. Rerun the preflight.

Do not uninstall Docker, modify system services or change host permissions for this exercise.

## 11. FIX — Diagnosis

Use the required troubleshooting chain:

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

Examples:
- `docker: command not found` indicates a CLI/PATH problem.
- A daemon connection error indicates the client exists but the engine is unavailable or inaccessible.
- A missing Compose subcommand indicates the Compose v2 plugin is absent or not discoverable.

Restore the normal PATH or restart the local Docker service, then rerun the validation.

## 12. EXPLAIN — Engineering Reasoning

In your lab report, explain:
1. Why does `docker --version` not prove Docker is operational?
2. What is the difference between the Docker client and daemon?
3. Why should a training team collect environment evidence before starting a lab?
4. Which environment details should be recorded, and which sensitive details must be excluded?

## 13. CHALLENGE — Independent Engineering

Extend the preflight report with one additional non-invasive check relevant to your operating system. The extension must:
- fail with a clear message if the prerequisite is missing;
- print the detected version or state when available;
- avoid printing environment secrets;
- preserve meaningful exit codes;
- include a short explanation in your report.

Do not modify the reference solution before submitting your implementation.

## 14. SOLUTION — Reference Implementation

The reference preflight is the script in `validation/preflight.sh`. The independent challenge solution is instructor-owned and is not provided in the learner path.

## 15. CLEANUP

This lab creates no cloud resources, containers, images or credentials. Remove any temporary PATH override and restore the normal shell session.

## 16. Evidence Checklist

- [ ] OS and architecture recorded.
- [ ] Git version recorded.
- [ ] Docker client and server verified.
- [ ] Docker Compose v2 verified.
- [ ] Controlled failure reproduced safely.
- [ ] Root cause and remediation documented.
- [ ] Independent extension completed.
- [ ] No credentials or sensitive values included.

## 17. Troubleshooting

| Symptom | Evidence | Likely cause | Next action |
|---|---|---|---|
| Docker CLI missing | `command -v docker` returns nothing | Docker not installed or PATH issue | Install supported Docker distribution or repair PATH |
| Cannot connect to daemon | `docker info` reports connection failure | Engine stopped or access unavailable | Start Docker Engine/Desktop and retry |
| Compose missing | `docker compose version` fails | Compose v2 plugin unavailable | Install/enable Compose v2 |
| Permission denied | Daemon socket access error | User/session lacks access | Follow platform-specific Docker access guidance; do not use broad permission changes |

## 18. GitHub-hosted VM execution and evidence

Latest successful execution: [Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642). The workflow uses an ephemeral Ubuntu 24.04 VM, exercises the real Docker Engine, executes the controlled failure/recovery checks and uploads sanitized evidence.


Run this lab on the disposable GitHub-hosted VM workflow L00-01 GitHub VM validation. The workflow uses ubuntu-24.04, executes the actual preflight against the runner's Docker daemon, runs the controlled failure tests, captures runtime state and uploads a sanitized evidence artifact. Record the workflow run URL and full repository commit SHA. No learner-owned VM or self-hosted runner is required.

From the repository root, capture a sanitized evidence bundle outside the repository:

~~~bash
bash labs/L00-01-workstation-readiness/validation/capture-vm-evidence.sh \
  /tmp/data2ai-evidence/L00-01/linux-vm/<run-id>
~~~

The script records OS/build, kernel, architecture, CPU count, memory, repository commit, Git/Docker/Compose versions, Docker daemon summary, disk information, preflight output, exit code and SHA-256 hashes. It deliberately does not collect hostnames, IP addresses, environment variables, credentials or shell history.

Windows-specific checks are reported separately by workflows that execute on windows-2022. Do not describe a Linux runner result as Windows or WSL2 validation.

Acceptance:
- [ ] The capture script runs on a clean VM and records the exact commit SHA.
- [ ] Git, Docker CLI, Docker daemon and Compose v2 checks pass.
- [ ] A controlled failure (Docker daemon stopped or CLI removed from a temporary PATH) is rejected.
- [ ] The environment is restored and preflight passes again.
- [ ] Evidence hashes verify and sensitive values are absent.
- [ ] Cleanup is confirmed; this lab must not leave containers or images behind.

The capture script is a reporting aid; the workflow's actual Docker daemon checks, controlled failure test, recovery and uploaded evidence establish the runtime result. The GitHub-hosted VM profile is the authoritative automated environment for this course.

## Definition of Done

The learner proves workstation readiness, safely reproduces and diagnoses one controlled failure, restores the environment, completes the challenge and submits a redacted evidence report.
