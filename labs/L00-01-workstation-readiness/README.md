> **Status:** BUILDING (CI passed; VM not run) · **Level:** Foundation · **Duration:** 30–45 minutes (to be measured)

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

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** [Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642) executed the preflight against the runner Docker Engine, exercised controlled failure/recovery and uploaded sanitized evidence. This proves the recorded GitHub-hosted profile only.

**G3 — clean workstation matrix: NOT RUN.** Execute on both clean snapshots:

| Profile | Required execution |
|---|---|
| WS-LINUX-2404 | Run `bash labs/L00-01-workstation-readiness/validation/preflight.sh`, controlled failure/recovery tests, then `capture-vm-evidence.sh` |
| WS-WIN11-WSL2 | Run `capture-vm-evidence.ps1` from PowerShell; open the WSL2 distro and run the Bash preflight and controlled failure/recovery tests against the Docker Desktop engine |

Linux evidence command:

~~~bash
bash labs/L00-01-workstation-readiness/validation/capture-vm-evidence.sh /tmp/data2ai-evidence/L00-01/WS-LINUX-2404
~~~

Windows evidence command (from repository root in PowerShell):

~~~powershell
.\labs\L00-01-workstation-readiness\validation\capture-vm-evidence.ps1 -OutputDirectory "$env:TEMP\data2ai-evidence\L00-01\WS-WIN11-WSL2"
~~~

The Windows helper checks Windows 11, Git, Docker CLI, Compose v2, Docker daemon reachability and at least one WSL2 distribution. Run the Bash preflight inside that WSL2 distribution as well. Preserve the exact commit, snapshot ID, commands, results, cleanup proof and SHA-256 manifest. Review host metadata before sharing.

**Acceptance:** both profiles must pass positive preflight, controlled failure, recovery and cleanup. A GitHub Actions runner does not substitute for either clean workstation snapshot. Record PASS/FAIL/BLOCKED/NOT RUN honestly; until both snapshots pass, this lab remains BUILDING.
## Definition of Done

The learner proves workstation readiness, safely reproduces and diagnoses one controlled failure, restores the environment, completes the challenge and submits a redacted evidence report.
