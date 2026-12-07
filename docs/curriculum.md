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

- Module 01: **BUILDING — CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run**. Academy Quality [Run #47827375706](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47827375706) passed the Vault/AppRole end-to-end integration. Not READY until instructor review, learner-facing challenge review and cohort pilot are complete.
- Module 02: **BUILDING — CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run**. Academy Quality [Run #47827375706](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47827375706) passed the IaC policy tests, positive/negative scanner fixtures, Trivy checks and hardened-container runtime integration. Not READY until instructor review and cohort pilot.
- Module 03: **BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run)**. Academy Quality [Run #47827375706](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47827375706) passed Semgrep, pip-audit, common-gate positive/negative fixtures and ZAP passive baseline against the ephemeral training target. Not READY until instructor review and cohort pilot.
- Module 04: **BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run)**. Academy Quality [Run #47827375706](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47827375706) passed SBOM structure/hash, Trivy/license risk policy, Cosign keyless signing, SLSA provenance and PostgreSQL fencing. Kind API-server [Run #47828759683](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759683) passed CEL type-checking, valid/invalid Deployment admission, direct-writer rejection, fencing monotonicity, scale denial and controller/receiver RBAC. L04-04 documents the Kubernetes admission boundary. Instructor and cohort release gates remain open.
- Module 00: **BUILDING — L00-01 passed on GitHub-hosted Ubuntu 24.04 VM** in [Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642), including live Docker daemon/container execution, controlled daemon-failure test, recovery, evidence hashing and artifact upload. Windows runner coverage remains separate. L00-02 STRIDE threat model validation also passed on GitHub-hosted Ubuntu 24.04 in [Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681): five regression tests passed, the complete model was accepted, the incomplete model was rejected and sanitized evidence was uploaded.
- Module 05: **BUILDING** — L05-01 policy validator passed on GitHub-hosted Ubuntu 24.04 in [Run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610): compliant workflow accepted, insecure workflow and injected mutable action rejected, 21 Module 05 regression tests passed and evidence artifact uploaded. Academy Quality also validates every repository workflow against the security policy. L05-02 capstone evidence gate passed on GitHub-hosted Ubuntu 24.04 in [Run #47828759617](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759617): 13 integrity tests, artifact digest/source binding, path traversal/tamper checks, exception expiry and fail-closed CLI behavior passed; sanitized evidence uploaded. Full cross-module capstone orchestration remains BUILDING.
- Overall course: **BUILDING**. No module is READY based on documentation or GitHub Actions CI alone. The required clean workstation VM matrix remains outstanding.
