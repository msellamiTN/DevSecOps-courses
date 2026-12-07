# Data2AI Academy — Real Environment and VM Validation Protocol

**Applies to:** every module, every lab and the integrated capstone.

## 1. Validation gates

| Gate | Environment | Evidence required |
|---|---|---|
| G0 — Static | Repository checkout | Documentation, schemas and source checks |
| G1 — CI | GitHub-hosted CI | Unit, integration, security and negative tests |
| G2 — Clean VM | Disposable learner VM | Installation, networking, permissions and runtime behavior |
| G3 — Operational | VM plus required services | End-to-end behavior, recovery and verified cleanup |
| G4 — Cohort | Instructor and learner pilot | Reproducibility, timing, instructions and challenge quality |

A pass at one gate never implies a pass at another. VALIDATED requires G0–G3 for the declared platform. READY additionally requires G4, instructor/security review, cleanup verification and release approval.

## 2. Reference VM profiles

### Linux
- Ubuntu 24.04 LTS x86_64, patched at test time.
- Baseline 2 vCPU, 8 GiB RAM and 40 GiB free disk; increase for Docker builds, Kubernetes or scanners.
- Non-root learner account; sudo only where explicitly required.
- Exact versions of Git, Python, Docker and security tools recorded.
- DNS, HTTPS egress, proxy behavior and required registries documented.

### Windows
- Windows 11 x64, patched at test time.
- WSL2 enabled with exact Ubuntu distribution/version recorded.
- Docker Desktop integration and PowerShell 7 where required by the lab.
- Verify path conversion, line endings, permissions, port forwarding, DNS/proxy and daemon connectivity.
- Linux-only CI is not evidence of Windows validation.

A lab may define another supported VM profile, but must declare it before execution.

## 3. Mandatory execution sequence for every lab

1. Provision a new disposable VM or revert a known clean snapshot.
2. Record provider, VM image, OS/build, CPU, RAM, disk, network and proxy profile.
3. Run preflight checks and record exact tool versions, DNS/HTTPS connectivity and permissions.
4. Clone the repository and record the full resolved commit SHA. Do not validate a moving branch without recording its SHA.
5. Follow the learner README from the first instruction. No instructor shortcuts or pre-existing host state.
6. Execute the positive path and capture actual service/API/runtime state.
7. Execute every required Break/Fix case and prove unsafe or unauthorized behavior is rejected for the intended reason.
8. Apply the fix, rerun the positive path and verify recovered state—not only a zero exit code.
9. Revert the snapshot and repeat the critical path at least once. Record nondeterminism and external dependency failures.
10. Revoke credentials, remove resources and temporary files, stop services, and verify cleanup.
11. Record PASS, FAIL, BLOCKED or NOT RUN for every acceptance criterion.

## 4. Evidence bundle

Store one bundle per lab, platform, commit and execution:

~~~text
evidence/<module-lab>/<platform>/<commit-sha>/<run-id>/
  manifest.json
  preflight.txt
  commands.log
  test-results/
  runtime-state/
  break-fix/
  cleanup.txt
  SHA256SUMS
~~~

The manifest records lab ID, repository, branch, full commit SHA, UTC timestamps, run ID, VM image/OS/build, architecture, CPU/RAM/disk, network profile, tool versions, command IDs and exit codes, criterion results, evidence references, cleanup outcome, limitations and reviewer.

Hash evidence with SHA-256. Redact tokens, passwords, private keys, personal data, sensitive IPs/hostnames and confidential data. Never upload .env files, credential stores, raw private keys, cloud-init secrets or unrestricted shell histories.

## 5. Safety constraints

- Use synthetic data, disposable identities, local test accounts and isolated networks.
- Never run exploit, DAST, destructive or misconfiguration exercises against production or shared infrastructure.
- Use least privilege; do not run the entire course as root/Administrator.
- Set explicit CPU, memory, disk, time and cloud-cost limits.
- Every resource, identity, token, container, image, volume, namespace and test artifact needs an owner and cleanup step.
- Failed cleanup means FAIL; retain resource identifiers for remediation.
- Cloud labs require a dedicated sandbox account/project/subscription with budget and quota controls.
- Never store secrets in logs or evidence.

## 6. Acceptance record

~~~json
{
  "lab_id": "LXX-YY",
  "commit": "<full-git-sha>",
  "platform": "<linux-vm|windows-wsl2-vm>",
  "gates": {
    "static": "PASS",
    "ci": "PASS",
    "clean_vm": "NOT_RUN",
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

Replace placeholders with observed values. Never pre-fill PASS. NOT_RUN and BLOCKED are honest states.

## 7. Course-wide VM execution matrix

| Module | Lab | Linux VM | Windows/WSL2 VM | Operational services | Cleanup |
|---|---|---|---|---|---|
| 00 | L00-01 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 01 | L01-01 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 01 | L01-02 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 01 | L01-03 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 02 | L02-01 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 02 | L02-02 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 02 | L02-03 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 03 | L03-01 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 03 | L03-02 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 03 | L03-03 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 04 | L04-01 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 04 | L04-02 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 04 | L04-03 | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| 05 | Integrated labs | NOT RUN | NOT RUN | NOT RUN | NOT RUN |

Update only from actual evidence. Add rows as labs are added.

## 8. Blockers and continuation

A blocked VM test does not stop unrelated work. Preserve the failed evidence, record the blocker, continue with the next independently executable lab, and return when the VM is available. Never relabel BLOCKED as PASS.

GitHub-hosted CI does not provide access to a user's VM. VM execution requires an explicitly provisioned and authorized disposable VM or a suitably isolated ephemeral self-hosted runner. Never place long-lived credentials or production access on a public-repository runner.
