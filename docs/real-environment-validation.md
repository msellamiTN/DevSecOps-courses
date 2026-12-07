# Data2AI Academy — GitHub-Hosted VM Validation Protocol

**Applies to every module, lab and integrated capstone.** All practical execution uses disposable GitHub-hosted Actions VMs. No learner-owned VM or self-hosted runner is required.

## 1. Execution model

GitHub-hosted runners are real, ephemeral virtual machines provisioned for each Actions job. They are the course's default clean execution environment.

| Gate | Environment | Meaning |
|---|---|---|
| G0 — Static | Repository checkout | Schemas, formatting, source and documentation |
| G1 — Automated | GitHub-hosted runner | Unit tests, deterministic fixtures and security checks |
| G2 — Runtime VM | GitHub-hosted Linux/Windows VM | Real installation, process, container, API and OS behavior |
| G3 — Operational | GitHub-hosted VM plus ephemeral services | End-to-end behavior, Break/Fix, recovery and cleanup |
| G4 — Cohort | Instructor/learner pilot | Pedagogy, timing and learner reproducibility; separate release gate |

**G2 and G3 are real VM execution**, not mocks. A GitHub-hosted runner counts when the workflow executes the lab's actual commands and services on the runner. A unit test with mocked commands is G1 evidence only. Record the exact runner label, OS image/build, architecture, tool versions, workflow run URL and full commit SHA.

No self-hosted runner is needed. Do not provision or request access to a user workstation. Use GitHub-hosted `ubuntu-24.04`, `windows-2022` or `macos-*` runners only where the lab requires them. Use Linux runners for Docker Engine, Kind and Linux service integration. Windows runner tests prove Windows behavior only for the commands actually executed; do not claim WSL2 unless WSL2 itself is installed and exercised.

## 2. Mandatory execution sequence for every lab

1. Checkout the exact commit SHA on a clean GitHub-hosted VM.
2. Record `runner.os`, `runner.arch`, `ImageOS`/OS build, CPU, memory, disk and exact tool versions.
3. Run the learner instructions from the first command, using the declared runner profile.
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

## 7. Continuous progression

A failure must be diagnosed and corrected, then rerun on a new GitHub-hosted VM. Do not stop unrelated modules while a blocked integration is being repaired. Keep PRs and branches in their intended state; do not merge without explicit authorization.

The GitHub-hosted VM is the real environment for this course's automated practical validation. A separate learner-owned VM is optional, not a prerequisite.
