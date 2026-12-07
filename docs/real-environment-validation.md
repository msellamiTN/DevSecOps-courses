# Data2AI Academy — CI, GitHub-Hosted VM and Clean Workstation VM Validation Protocol

**Applies to every module, lab and integrated capstone.** GitHub-hosted Actions VMs provide repeatable CI/runtime evidence. In addition, the course release baseline requires clean workstation snapshot validation on Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop. These are separate evidence profiles; neither substitutes for the other.

## 1. Execution model

GitHub-hosted runners are real, ephemeral virtual machines provisioned for each Actions job. They are the course's default clean execution environment.

| Gate | Environment | Meaning |
|---|---|---|
| G0 — Static | Repository checkout | Schemas, formatting, source and documentation |
| G1 — Automated | GitHub-hosted runner | Unit tests, deterministic fixtures and security checks |
| G2 — Runtime VM | GitHub-hosted Linux/Windows VM | Real installation, process, container, API and OS behavior |
| G3 — Operational | GitHub-hosted VM plus ephemeral services | End-to-end behavior, Break/Fix, recovery and cleanup |
| G4 — Cohort | Instructor/learner pilot | Pedagogy, timing and learner reproducibility; separate release gate |

**G2 is real GitHub-hosted VM execution**, not a mock. A runner counts when it executes the lab's actual commands and services. **G3 is a separate clean workstation VM gate** and is not satisfied by Actions runners. A unit test with mocked commands is G1 evidence only. Record exact runner labels, OS image/build, architecture, tool versions, VM snapshot identifier, full commit SHA and evidence hashes.

GitHub-hosted runners remain mandatory for automated checks. The G3 workstation matrix is executed only on disposable, clean snapshots supplied for the course validation; it is not a production workstation. Use Ubuntu 24.04 for Linux behavior. On Windows, verify WSL2 is installed and active and that Docker Desktop's WSL2 engine is running; a `windows-2022` Actions runner does not prove this.

## 2. Clean workstation snapshot profiles (G3)

The following two profiles are required before a lab can be marked VALIDATED for the course's workstation baseline:

| Profile ID | Snapshot | Required observations |
|---|---|---|
| WS-LINUX-2404 | Clean Ubuntu 24.04 VM | OS release, kernel, CPU/RAM/disk, Git, Docker Engine, Compose, required lab tools and daemon readiness |
| WS-WIN11-WSL2 | Clean Windows 11 VM with WSL2 and Docker Desktop | Windows build, WSL version/status, distro release, Docker Desktop/client/server, Compose, Git, PowerShell policy and host↔WSL/container networking |

For each lab, start from a clean snapshot or restore the documented baseline snapshot. Run the learner instructions from the beginning; do not reuse state from another lab unless the lab explicitly defines a prerequisite artifact. Capture preflight, positive path, negative/Break path, remediation, retest and cleanup. If a tool is unsupported on one platform, record a bounded, justified platform limitation and do not mark the full cross-platform requirement PASS.

The Linux evidence helper is `labs/L00-01-workstation-readiness/validation/capture-vm-evidence.sh`. The Windows companion is `capture-vm-evidence.ps1` in the same validation directory. Evidence files must be sanitized and SHA-256 hashed.

## 2. Mandatory execution sequence for every lab

1. Checkout the exact commit SHA on a clean GitHub-hosted VM.
2. Record `runner.os`, `runner.arch`, `ImageOS`/OS build, CPU, memory, disk and exact tool versions.
3. Run the learner instructions from the first command on the GitHub-hosted runner; repeat the complete learner path on both G3 clean workstation snapshots.
4. Execute the positive path against actual local services, containers, APIs or ephemeral test infrastructure—not only mocks.
5. Execute the lab's Break/Fix scenarios and assert the expected failure reason.
6. Apply the remediation and rerun the positive path.
7. Verify runtime state and operational invariants, not only exit codes.
8. Repeat critical operations when idempotency/recovery is part of the lab.
9. Clean up processes, containers, volumes, temporary credentials and test resources; verify cleanup.
10. Upload sanitized evidence as a GitHub Actions artifact with a bounded retention period.

For cloud labs, use only short-lived GitHub OIDC identity into a dedicated sandbox account with least privilege, budget and cleanup controls. If cloud credentials are not configured, run local/provider-independent portions and mark cloud execution BLOCKED—not PASS.

## 3. Evidence contract

Each workflow should upload an artifact named:

~~~text
data2ai-evidence-<lab-id>-<runner-os>-<commit-short-sha>
~~~

Recommended contents:

~~~text
manifest.txt
preflight.txt
commands.log
runtime-state/
break-fix/
cleanup.txt
SHA256SUMS
~~~

The manifest records lab ID, repository, branch, full commit SHA, UTC timestamps, run ID/URL, runner label, OS/build, architecture, CPU/RAM/disk, network profile, tool versions, command exit codes, criterion results, cleanup outcome and limitations.

Hash evidence with SHA-256. Never upload `.env`, credential stores, tokens, passwords, private keys, unrestricted shell history, personal data or confidential client data. Redact sensitive host/network details when needed.

## 4. Safety and reliability

- Use synthetic data and ephemeral services.
- Never run exploit, DAST or destructive exercises against production or shared infrastructure.
- Use least privilege and bounded workflow timeouts.
- Pin actions and security-sensitive tool versions; verify downloaded tool checksums where practical.
- Every created resource must have a cleanup trap/step. Cleanup failure means FAIL.
- Never use persistent production credentials on public-repository runners.
- GitHub-hosted runner state is disposable; artifacts are the retained evidence.

## 5. Acceptance record

~~~json
{
  "lab_id": "LXX-YY",
  "commit": "<full-git-sha>",
  "runner": {
    "label": "ubuntu-24.04",
    "os": "<observed>",
    "architecture": "<observed>"
  },
  "gates": {
    "static": "NOT_RUN",
    "ci": "NOT_RUN",
    "runtime_vm": "NOT_RUN",
    "operational": "NOT_RUN",
    "cohort": "NOT_RUN"
  },
  "criteria": [
    {
      "id": "AC-01",
      "description": "Observable functional or security requirement",
      "result": "NOT_RUN",
      "evidence": null
    }
  ],
  "cleanup": "NOT_RUN",
  "limitations": []
}
~~~

Use only observed values. A mocked test cannot be reported as runtime VM evidence.

## 6. Course execution matrix

Track every lab and runner profile independently. Use workflow runs and uploaded evidence as the source of truth. Do not infer a result for another OS from a Linux run.

| Module | Lab | GitHub Linux VM | GitHub Windows VM | Operational services |
|---|---|---|---|---|
| 00 | L00-01 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — Docker runtime + Break/Fix |
| 00 | L00-02 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — STRIDE model, negative fixture, risk consistency |
| 01 | L01-01 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — Vault Compose deployment |
| 01 | L01-02 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — AppRole and policy integration |
| 01 | L01-03 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — application secret retrieval |
| 02 | L02-01 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — Trivy image/filesystem/secret scan |
| 02 | L02-02 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — hardened container runtime |
| 02 | L02-03 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — IaC policy positive/negative checks |
| 03 | L03-01 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — Semgrep positive/negative scans |
| 03 | L03-02 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — pip-audit positive/negative scans |
| 03 | L03-03 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — ZAP passive baseline on ephemeral target |
| 04 | L04-01 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — CycloneDX/SPDX SBOM validation |
| 04 | L04-02 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — Cosign keyless signature verification |
| 04 | L04-03 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — SLSA provenance verification |
| 04 | L04-04 | PASS — GitHub ubuntu-24.04 / Kind Kubernetes 1.30 | NOT RUN | PASS — CEL admission, RBAC, fencing and cleanup |
| 05 | L05-01 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — policy positive/negative + repository workflow scan |
| 05 | L05-02 | PASS — GitHub ubuntu-24.04 | NOT RUN | PASS — evidence integrity, digest binding, fail-closed CLI |
| 05 | Integrated capstone | NOT RUN | NOT RUN | NOT RUN |

## 7. VALIDATED status gate\n\nA lab is **VALIDATED** only when G0, G1, G2, G3 and applicable G4 checks pass, both workstation snapshot profiles have retained sanitized evidence, and cleanup succeeds. If either clean snapshot is unavailable or untested, report **BUILDING (CI passed; clean VM not run)**. A Windows Actions job is not a substitute for Windows 11 + WSL2 + Docker Desktop.\n\n## 8. Continuous progression

A failure must be diagnosed and corrected, then rerun on a new GitHub-hosted VM. Do not stop unrelated modules while a blocked integration is being repaired. Keep PRs and branches in their intended state; do not merge without explicit authorization.

The GitHub-hosted VM is the real environment for this course's automated practical validation. A separate learner-owned VM is optional, not a prerequisite.


## 9. Clean workstation validation matrix

| Lab | Ubuntu 24.04 clean VM | Windows 11 + WSL2 + Docker Desktop | Status |
|---|---|---|---|
| L00-01 / L00-02 | NOT RUN | NOT RUN | BUILDING |
| L01-01..03 | NOT RUN | NOT RUN | BUILDING |
| L02-01..03 | NOT RUN | NOT RUN | BUILDING |
| L03-01..03 | NOT RUN | NOT RUN | BUILDING |
| L04-01..04 | NOT RUN | NOT RUN | BUILDING |
| L05-01..02 | NOT RUN | NOT RUN | BUILDING |
| Integrated SecureBank capstone | NOT RUN | NOT RUN | BUILDING |

Update a cell only after executing the exact lab on the named clean snapshot and retaining its evidence artifact. Do not infer results from another lab, platform or commit.
