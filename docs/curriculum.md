# D2AI-SEC-101 — Curriculum and Learning Path

> **Unlock the power of your data with Data2AI. Decision Driven.**

## Course philosophy

**Read less. Build more. Break it. Fix it. Explain it. Automate it. Defend it.**

The course is build-first, scenario-driven and evidence-based. Learners progress from understanding security objectives to engineering a secure software delivery workflow.

## Proposed delivery

- 35 guided hours across five days.
- Six modules.
- Progressive practical labs and one integrated capstone.
- Instructor-led and self-paced delivery variants.
- Duration and lab timings to be validated in a pilot cohort.

## Learning path

| Module | Topics | Exit artifact |
|---|---|---|
| 00 — Foundations | DevSecOps, secure SDLC, Git, Docker, threat modeling, environment readiness | Workstation readiness evidence and course threat model |
| 01 — Secrets Management | Vault architecture, auth methods, policies, KV, dynamic secrets, rotation, Kubernetes integration | Application retrieves secrets without embedding credentials |
| 02 — Container & IaC Security | Trivy image/filesystem/config/secret scanning, image hardening, Terraform and Kubernetes misconfiguration | Hardened non-root image, remediated IaC and actionable scan report |
| 03 — Application Security | OWASP ASVS/WSTG context, Semgrep SAST, SCA, OWASP ZAP DAST, triage and retesting | Findings register with remediation and retest evidence |
| 04 — Supply Chain Security | SBOM, CycloneDX, SPDX, Trivy vulnerability/license policy, Cosign, signatures, attestations and SLSA | Risk-evaluated SBOM and signed, provenance-verified artifact |
| 05 — Secure CI/CD | Workflow identity, permissions, security gates, artifact promotion, evidence, capstone | End-to-end secure pipeline and technical defense |

## Learning contract

Every major lab follows:

**LEARN → BUILD → VALIDATE → BREAK → FIX → EXPLAIN → CHALLENGE → SOLUTION → CLEANUP**

## Competency progression

`UNDERSTAND → IMPLEMENT → VALIDATE → DIAGNOSE → REMEDIATE → ENGINEER`

## Status

- Module 00: **VALIDATED — GitHub-hosted ubuntu-24.04 profile**. [L00-01 Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642) passed Docker runtime, controlled daemon failure, recovery and evidence hashing. [L00-02 Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681) passed STRIDE positive/negative fixtures and uploaded sanitized evidence.
- Module 01: **VALIDATED — GitHub-hosted ubuntu-24.04 profile**. [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) passed L01-01 Vault deployment, L01-02 AppRole/policy tests and L01-03 application secret retrieval, redaction and non-root runtime checks.
- Module 02: **VALIDATED — GitHub-hosted ubuntu-24.04 profile**. [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) passed L02-01 Trivy image/filesystem/secret scanning, L02-02 hardened container runtime and L02-03 Terraform/Kubernetes IaC validation.
- Module 03: **VALIDATED — GitHub-hosted ubuntu-24.04 profile**. [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) passed L03-01 Semgrep vulnerable/fixed fixtures, L03-02 pip-audit vulnerable/patched fixtures and L03-03 ZAP passive baseline against the local ephemeral target.
- Module 04: **BUILDING — GitHub-hosted runtime evidence exists; latest consolidated-head revalidation is in progress**. SBOM/Cosign/provenance, PostgreSQL fencing, VEX, Kubernetes 1.30 admission/RBAC and PostgreSQL-to-Kubernetes effect integration have recorded passing jobs. [Kind admission/RBAC Run #47832092716](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092716) and [PostgreSQL-to-Kubernetes Run #47832092958](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092958) passed. The Academy workflow also exposed strict MkDocs instructor-guide link warnings; the links are corrected and the full quality workflow is being rerun.
- Module 05: **VALIDATED — GitHub-hosted ubuntu-24.04 profile**. [L05-01 Run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610) passed secure/insecure workflow policy tests. [L05-02 Run #47828759617](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759617) passed 13 capstone evidence integrity tests and fail-closed CLI checks.
- Overall course: **BUILDING**. The latest integrated SecureBank release decision must pass on one exact integration commit. Instructor review and cohort pilot remain separate READY gates.

