# Module 05 — Secure CI/CD and Integrated Capstone

> **Status:** BUILDING (CI passed; VM not run) · **Target duration:** 7 hours · **Level:** Practitioner / Advanced

## Mission

Integrate secrets, source, dependency, container, IaC, SBOM, signing, provenance and deployment controls into one coherent pipeline with explicit, evidence-backed release decisions.

## Competencies

Learners can design pipeline stages, scope workflow permissions, separate untrusted pull requests from trusted release jobs, retrieve secrets safely, configure security gates, preserve evidence, verify artifacts before deployment and explain exceptions.

## Lesson sequence

1. CI/CD threat model: source, event, runner, workflow identity, artifact and deployment.
2. Least-privilege workflow permissions, SHA-pinned actions and protected environments.
3. Secure secret retrieval and short-lived OIDC identity.
4. SAST, SCA, Trivy and SBOM orchestration.
5. Signing, attestation and artifact verification before promotion.
6. Gate design: block, warn, exception, ownership and expiry.
7. Fenced deployment, admission control, rollback and cleanup.
8. Capstone implementation, incident-style diagnosis and technical defense.

## Labs

- [L05-01 — Secure CI/CD Pipeline Baseline](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L05-01-secure-pipeline): workflow trust, permissions, action pinning and secret exposure policy.
- [L05-02 — SecureBank End-to-End Delivery Capstone](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L05-02-securebank-capstone): integrate all module controls into an evidence-backed release.

## Capstone mission

Deliver a fictional banking transaction API through a pipeline that retrieves secrets safely, tests source and dependencies, scans and inventories the image, signs and verifies the artifact, deploys only the verified artifact to an isolated environment, and runs DAST against that environment.

## GitHub-hosted execution

- [L05-01 policy validation — GitHub VM run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610).
- [L05-02 capstone evidence gate — GitHub VM run #47828759617](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759617).
- Academy Quality statically validates every workflow in `.github/workflows/` against the Module 05 policy.

The course uses disposable GitHub-hosted Actions VMs as the real automated runtime environment. Linux runners execute Docker, Vault, scanners, PostgreSQL and Kind integration; Windows runners execute Windows-specific checks. GitHub-hosted Actions runners provide G2 runtime evidence; the clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop G3 workstation matrix is also required before VALIDATED. Record exact runner labels, OS images, commit SHAs, workflow URLs and sanitized artifacts.

## Evidence

Pipeline definition, sanitized logs, scan reports, SBOM, artifact digest, signature/provenance verification, promotion receipt, deployment proof, DAST report, cleanup evidence and technical defense.

## Exit criteria

Learner can defend the architecture, show the gates blocking deliberately introduced violations, demonstrate remediation and recovery, prove artifact-to-deployment identity and explain residual risks. Production readiness remains a separate assurance decision.
