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

- Module 01: **BUILDING — CI Linux reference profile passed; clean-VM validation NOT RUN** with three executable labs and a digest-pinned Vault Compose environment. Not READY pending Windows/WSL2 and Linux workstation pilots, instructor review and cohort feedback.
- Module 02: **BUILDING — CI Linux reference profile passed; clean-VM validation NOT RUN** — strict documentation build, 11 policy tests, positive/negative IaC scans, custom synthetic-secret detection, and hardened-container runtime checks passed in GitHub Actions run [#129](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47571809443). Not READY pending Windows/WSL2 and Linux learner-workstation pilots, instructor review and cohort feedback.
- Module 03: **BUILDING — GitHub-hosted Linux CI reference profile passed; clean-VM validation NOT RUN** — Run [#152](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47577619122) passed strict docs, Vault E2E, Semgrep/SCA positive-negative fixtures and common gate, ZAP passive baseline, Module 02 checks, hardened container, CycloneDX/SPDX SBOM validation and evidence archive. Not READY pending instructor review, Windows/WSL2 and Linux workstation pilots, cohort feedback and verified learner cleanup.
- Module 04: **BUILDING — latest Kubernetes API/RBAC and Academy checks are under revalidation; clean-VM validation NOT RUN** — SBOM structural/hash validation, Trivy vulnerability and CycloneDX license risk policy, Cosign keyless signing, exact identity checks and SLSA provenance verification implemented. Full Academy + cryptographic reference profile passed in [Run #178](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47695125777); the subsequent risk-gate extension is under CI validation in [Run #184](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47695641134). Not READY pending workstation/instructor/learner release gates.
- Module 00: **BUILDING — L00-01 passed on GitHub-hosted Ubuntu 24.04 VM** in [Run #47825681470](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47825681470), including live Docker daemon/container execution, controlled daemon-failure test, recovery, evidence hashing and artifact upload. Windows runner coverage remains separate. L00-02 STRIDE threat model validation also passed on GitHub-hosted Ubuntu 24.04 in [Run #47825681190](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47825681190): five regression tests passed, the complete model was accepted, the incomplete model was rejected and sanitized evidence was uploaded.
- Module 05: **BUILDING** — L05-01 policy validator passed on GitHub-hosted Ubuntu 24.04 in [Run #47825681147](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47825681147): compliant workflow accepted, insecure workflow and injected mutable action rejected, 21 Module 05 regression tests passed and evidence artifact uploaded. Academy Quality also validates every repository workflow against the security policy. L05-02 capstone evidence gate passed on GitHub-hosted Ubuntu 24.04 in [Run #47825681144](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47825681144): 13 integrity tests, artifact digest/source binding, path traversal/tamper checks, exception expiry and fail-closed CLI behavior passed; sanitized evidence uploaded. Full cross-module capstone orchestration remains BUILDING.
- Overall course: **BUILDING**. No module is READY based on documentation alone.
