# Data2AI Academy — CI, GitHub-Hosted VM and Clean Workstation VM Validation Protocol

**Applies to every module, lab and integrated capstone.** GitHub-hosted Actions VMs provide repeatable CI/runtime evidence. The course release baseline additionally requires clean workstation snapshot validation on Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop. These are distinct evidence profiles; neither substitutes for the other.

## 1. Validation gates

| Gate | Environment | Meaning |
|---|---|---|
| G0 — Static | Repository checkout | Schemas, formatting, source and documentation |
| G1 — CI | GitHub Actions | Unit tests, deterministic fixtures and security checks |
| G2 — GitHub-hosted runtime VM | Disposable Actions Linux/Windows VM | Actual commands, processes, containers, APIs and ephemeral services |
| G3 — Clean workstation VM matrix | Ubuntu 24.04 snapshot and Windows 11 + WSL2 + Docker Desktop snapshot | Complete learner path, host integration, networking, Break/Fix, recovery and cleanup on both profiles |
| G4 — Operational | Applicable VM profile plus ephemeral services | End-to-end behavior, idempotency, failure recovery and verified cleanup |
| G5 — Cohort | Instructor/learner pilot | Pedagogy, timing, learner reproducibility and feedback; separate READY gate |

A GitHub-hosted runner is a real VM for G2 when it executes the actual lab commands and services. It is **not** a substitute for G3. A mocked unit test is G1 only. A Windows Actions job does not prove WSL2 or Docker Desktop behavior unless those exact components are installed and exercised; it still does not replace the clean Windows 11 snapshot.

## 2. Required clean workstation profiles (G3)

| Profile ID | Snapshot | Required observations |
|---|---|---|
| WS-LINUX-2404 | Clean Ubuntu 24.04 VM | OS release, kernel, CPU/RAM/disk, Git, Docker Engine, Compose, required lab tools and daemon readiness |
| WS-WIN11-WSL2 | Clean Windows 11 VM with WSL2 and Docker Desktop | Windows build, WSL version/status, distro release, Docker Desktop/client/server, Compose, Git, PowerShell policy and host↔WSL↔container networking |
| WS-WIN11-HYPERV-VAGRANT | Windows with Hyper-V + Vagrant guest (`env/vagrant/`, `boxen/ubuntu-24.04`) | Vagrant/provider versions, box version, VM CPU/RAM, guest OS release, `~/toolchain-versions.txt` contents, snapshot/restore behavior. May substitute for WS-WIN11-WSL2 — inside the guest it is a full Linux env; record which profile ran. **Recorded 2026-12-07**: `vagrant up` succeeded on two M2i formateur hosts (Vagrant 2.4.9, Hyper-V, Default Switch DHCP). Guest `devsec` (Ubuntu 24.04, `devsec.mylab` via devsec-hosts, `~/formation` scripts). `installer.sh socle` → docker.io Engine 29.1.3 + compose; `hello-world` pulled+ran; repo cloned in-guest. First-run defects found+fixed: boxen box (generic has no hyperv build), provisioner paths, ps1 cp1252 parse. Snapshot/restore: not yet exercised |

Start each lab from a clean snapshot or restore the documented baseline. Run learner instructions from the first command; do not reuse state from another lab unless explicitly declared as a prerequisite. Capture preflight, positive path, negative/Break path, remediation, retest and cleanup. If a tool is unsupported on one platform, document the limitation and do not mark the cross-platform gate PASS without an approved exception.

Evidence helpers:
- Linux: `labs/L00-01-workstation-readiness/validation/capture-vm-evidence.sh`
- Windows: `labs/L00-01-workstation-readiness/validation/capture-vm-evidence.ps1`

Both helpers produce sanitized system/tool observations and SHA-256 evidence manifests. Review outputs for sensitive host metadata before sharing.

## 3. Mandatory execution sequence for every lab

1. Checkout the exact commit SHA on a clean GitHub-hosted VM for G2.
2. Record runner label, OS image/build, architecture, CPU, memory, disk, network profile and exact tool versions.
3. Restore the clean Ubuntu 24.04 snapshot and run the full learner path.
4. Restore the clean Windows 11 + WSL2 + Docker Desktop snapshot and run the full learner path.
5. Execute positive and negative paths against actual local services, containers or APIs—not only mocks.
6. Execute each controlled Break/Fix case and assert the expected failure reason.
7. Apply remediation and rerun the positive path.
8. Verify runtime state and operational invariants, not only exit codes.
9. Repeat critical operations where idempotency/recovery is part of the lab.
10. Clean up processes, containers, volumes, temporary credentials and test resources; verify cleanup.
11. Upload sanitized evidence with bounded retention and record the evidence hashes.

For cloud labs, use only short-lived GitHub OIDC identity into a dedicated sandbox account with least privilege, budget and cleanup controls. If cloud credentials are not configured, mark cloud execution BLOCKED—not PASS.

## 4. Evidence contract

Each run should retain an artifact named:

~~~text
data2ai-evidence-<lab-id>-<profile-id>-<commit-short-sha>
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

The manifest records lab ID, repository, branch, full commit SHA, UTC timestamps, workflow/run URL where applicable, snapshot/profile ID, OS/build, architecture, CPU/RAM/disk, network profile, tool versions, command exit codes, criterion results, cleanup outcome and limitations.

Never upload `.env`, credential stores, tokens, passwords, private keys, unrestricted shell history, personal data or confidential client data. Redact sensitive host/network details. Hash retained evidence with SHA-256.

## 5. Safety and reliability

- Use synthetic data and ephemeral services.
- Never run exploit, DAST or destructive exercises against production or shared infrastructure.
- Use least privilege and bounded workflow timeouts.
- Pin actions and security-sensitive tool versions; verify downloaded tool checksums where practical.
- Every created resource must have a cleanup trap/step. Cleanup failure means FAIL.
- Never use persistent production credentials on public-repository runners.
- GitHub-hosted runner state is disposable; sanitized artifacts are the retained evidence.

## 6. Acceptance record

~~~json
{
  "lab_id": "LXX-YY",
  "commit": "<full-git-sha>",
  "profiles": {
    "github_hosted": {"result": "NOT_RUN", "run_url": null},
    "ubuntu_24_04_clean_vm": {"result": "NOT_RUN", "snapshot_id": null},
    "windows_11_wsl2_docker_desktop": {"result": "NOT_RUN", "snapshot_id": null}
  },
  "gates": {
    "static": "NOT_RUN",
    "ci": "NOT_RUN",
    "github_runtime_vm": "NOT_RUN",
    "clean_workstation_vm_matrix": "NOT_RUN",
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

Use only observed values. Never pre-fill PASS. A mocked test cannot be reported as runtime VM evidence.

## 7. GitHub-hosted CI/runtime execution matrix

Track GitHub-hosted results independently from the clean workstation matrix. These are existing Actions results and do not imply G3 completion.

| Module | Lab | GitHub Linux VM | GitHub Windows VM | Operational evidence |
|---|---|---|---|---|
| 00 | L00-01 | PASS — ubuntu-24.04 | NOT RUN | Docker runtime + Break/Fix |
| 00 | L00-02 | PASS — ubuntu-24.04 | NOT RUN | STRIDE model and negative fixture |
| 00 | L00-04 | PASS — ubuntu-24.04 | NOT RUN | Non-root container, health endpoint, HEALTHCHECK, runtime restrictions and cleanup |
| 01 | L01-01 | PASS — ubuntu-24.04 | NOT RUN | Vault Compose deployment |
| 01 | L01-02 | PASS — ubuntu-24.04 | NOT RUN | AppRole and policy integration |
| 01 | L01-03 | PASS — ubuntu-24.04 | NOT RUN | Application secret retrieval |
| 02 | L02-01 | PASS — ubuntu-24.04 | NOT RUN | Trivy image/filesystem/secret scan |
| 02 | L02-02 | PASS — ubuntu-24.04 | NOT RUN | Hardened container runtime |
| 02 | L02-03 | PASS — ubuntu-24.04 | NOT RUN | IaC policy positive/negative checks |
| 03 | L03-01 | PASS — ubuntu-24.04 | NOT RUN | Semgrep positive/negative scans |
| 03 | L03-02 | PASS — ubuntu-24.04 | NOT RUN | pip-audit positive/negative scans |
| 03 | L03-03 | PASS — ubuntu-24.04 | NOT RUN | ZAP passive baseline on ephemeral target |
| 04 | L04-01 | PASS — ubuntu-24.04 | NOT RUN | CycloneDX/SPDX SBOM validation |
| 04 | L04-02 | PASS — ubuntu-24.04 | NOT RUN | Cosign keyless signature verification |
| 04 | L04-03 | PASS — ubuntu-24.04 | NOT RUN | SLSA provenance verification |
| 04 | L04-04 | PASS — ubuntu-24.04 / Kind 1.30 | NOT RUN | CEL admission, RBAC, fencing and cleanup |
| 05 | L05-01 | PASS — ubuntu-24.04 | NOT RUN | Workflow policy positive/negative checks |
| 05 | L05-02 | PASS — ubuntu-24.04 | NOT RUN | Evidence integrity and fail-closed CLI |
| 05 | Integrated capstone | NOT RUN | NOT RUN | NOT RUN |

## 8. VALIDATED status gate

A lab is **VALIDATED** only when G0, G1, G2, G3 and applicable G4 checks pass, both clean workstation snapshots have retained sanitized evidence, and cleanup succeeds. If either clean snapshot is unavailable or untested, report **BUILDING (CI passed; VM not run)**. A Windows Actions job is not a substitute for Windows 11 + WSL2 + Docker Desktop.

## 9. Continuous progression

A failure must be diagnosed and corrected, then rerun on a new clean snapshot and, where applicable, a new GitHub-hosted VM. Continue independent module work while blocked integration work is repaired. Keep PRs in their intended state; do not merge before all gates pass.

## 10. Clean workstation validation matrix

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
