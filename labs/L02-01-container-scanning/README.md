# L02-01 — Scan and Triage a Container Image

> **Status:** BUILDING (CI passed; VM not run) · **Practitioner** · **120 minutes**

## Business Scenario and Mission

SecureBank must review its transaction API image before promotion. Use Trivy against a local image and synthetic repository fixtures. Produce machine-readable evidence and distinguish scanner signals from risk decisions.

## Learning Objectives

- Run image, filesystem and secret scans.
- Record Trivy version, DB metadata, scan time and image digest.
- Export and inspect JSON reports.
- Assess severity, fix availability, applicability and runtime exposure.
- Configure a gate without hiding findings.

## Architecture

```mermaid
flowchart TD
  Source[Source and fixtures] --> FS[Filesystem scan]
  Source --> Secret[Secret scan]
  Dockerfile[Dockerfile] --> Build[Local build]
  Build --> Image[Local image]
  Image --> Scan[Image scan]
  FS --> Evidence[JSON evidence]
  Secret --> Evidence
  Scan --> Evidence
  Evidence --> Triage[Human triage and gate]
```

## Prerequisites

- Docker Engine (see L00-01 Task 0 if absent), Git, Python 3.
- **Trivy v0.76.0** (pinned for this course). Install on Linux/macOS from the official channel:

  ```bash
  curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh \
    | sudo sh -s -- -b /usr/local/bin v0.76.0
  trivy --version   # expect "Version: 0.76.0"
  ```

- Initial DB download requires approved registry access or a preloaded approved cache. Record exact versions; never infer a certified version from an unpinned package-manager install.

## LEARN

Trivy can inspect image packages, filesystem dependencies, secrets and configuration. These scanners have different coverage. A successful scan proves only that the scan completed. Vulnerability results depend on the DB snapshot; do not promise a fixed CVE count.

## BUILD — Step-by-Step Tasks

### Task 1 — Initialize `practice/` and scan the training image and filesystem

- **Working directory:** repository root
- **Target files:** `labs/L02-01-container-scanning/practice/image-vulnerabilities.json`, `practice/filesystem.json` (create)

1. Create your practice branch and directories:

   ```bash
   git checkout -b practice/L02-01
   mkdir -p labs/L02-01-container-scanning/practice
   ```

2. Build the starter image and run Trivy image + filesystem scans into `practice/`:

   ```bash
   trivy --version
   trivy image --download-db-only
   docker build -t securebank-api:training -f labs/L02-02-container-hardening/starter/Dockerfile labs/L02-02-container-hardening/starter
   trivy image --scanners vuln --format json --output labs/L02-01-container-scanning/practice/image-vulnerabilities.json securebank-api:training
   trivy fs --scanners vuln,secret,misconfig --format json --output labs/L02-01-container-scanning/practice/filesystem.json .
   ```

3. Also scan the synthetic secret fixture:

   ```bash
   trivy fs --secret-config labs/L02-01-container-scanning/fixtures/trivy-secret.yaml \
     --scanners secret --format json \
     --output labs/L02-01-container-scanning/practice/secret-fixture.json \
     labs/L02-01-container-scanning/fixtures/secret-fixture.conf
   ```

### Task 2 — Document triage in `practice/triage-summary.md`

- **Target file:** `labs/L02-01-container-scanning/practice/triage-summary.md` (create)
- **Goal:** Record image digest, Trivy version/DB metadata, top findings by severity/package, fix availability, and confirm no raw secret value is copied.

??? tip "Hint — Inspect JSON findings quickly with Python"
    Use `python3 -c "import json, pathlib; d=json.loads(pathlib.Path('labs/L02-01-container-scanning/practice/image-vulnerabilities.json').read_text()); print(sorted(d))"` to inspect report keys before writing your summary.

## VALIDATE — Automated Self-Check

```bash
python3 labs/L02-01-container-scanning/validation/verify.py --target practice
```

Expected output:

```text
[PASS] Task 1 — image-vulnerabilities.json is valid Trivy JSON
[PASS] Task 1 — filesystem.json is valid Trivy JSON
[PASS] Task 2 — triage-summary.md documents findings without raw secret values
LAB SCORE: 3/3 PASS
```

- [ ] Image and filesystem scans complete.
- [ ] JSON reports parse.
- [ ] Tool version, DB metadata, scan timestamp and image digest recorded.
- [ ] Findings grouped by severity and package.
- [ ] Applicability and fix availability reviewed.
- [ ] Scanner failure is not reported as a clean scan.

## BREAK

Scan the synthetic fake-token fixture at `fixtures/secret-fixture.conf`. It is not a valid credential. Capture the finding without copying its value into evidence.

## FIX

Remove the synthetic secret and rescan. If a real credential is ever found, revoke/rotate it first; deleting a line alone is insufficient. Preserve unrelated findings and avoid broad exclusions.

## EXPLAIN

Explain why scanner exit code is not a complete risk assessment, why CVE output changes over time, how reachability and exposure affect triage, and why reports must be published even when a gate fails.

## CHALLENGE

Scan a second instructor-selected local image. Submit a triage table with artifact digest, DB metadata, severity, package, fix, applicability, business impact and remediation. If no findings are returned, explain the coverage and evidence; do not invent a minimum count.

## SOLUTION

Instructor reference material is separate. Complete the challenge first.

## CLEANUP

```bash
docker image rm securebank-api:training
rm -rf reports
```

## Troubleshooting

| Symptom | Evidence | Likely cause | Response |
|---|---|---|---|
| DB download fails | Registry/network error | Egress/proxy | Approved preloaded cache; record provenance |
| Empty findings | Empty result arrays | Clean target or coverage gap | Inspect package inventory and scanner logs |
| Scan slow | DB download/layer analysis | Cold cache or large image | Prewarm approved DB and reduce image size |
| Non-zero exit | Scanner output | Policy or execution failure | Inspect report; distinguish gate from scanner error |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L02-01/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

Reproducible scan evidence, reasoned triage, successful synthetic-secret Break/Fix and verified cleanup.
