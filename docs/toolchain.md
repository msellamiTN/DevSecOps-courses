# Toolchain and Compatibility Policy

## Policy
A course toolchain is a tested compatibility set, not a list of latest-version guesses. Each release records the operating system, tool version, installation source, checksum or provenance where practical, and validation date.

## Core tools
| Tool | Purpose | Initial policy |
|---|---|---|
| Git | Source control | CI reference: 2.56.1 (2026-12-05) |
| Docker Engine/Desktop | Local container runtime | CI reference: Docker Engine 29.4.2 (2026-12-05); learner workstation compatibility remains a pilot gate |
| Docker Compose | Multi-container orchestration | CI reference: v5.1.3 (2026-12-05); learner workstation compatibility remains a pilot gate |
| HashiCorp Vault | Secrets management | Module 01 baseline: `hashicorp/vault:2.2.2@sha256:dfa48c2fa2b0099ccb47681ec5c4804bf5aec9d6879ecfee07ad4b92a5427ad6`; resolved image digest captured and validated on CI Linux runner |
| Trivy | Vulnerability, secret, misconfiguration scanning and SBOM generation | **0.77.0** pinned; Linux binary downloaded from official release and SHA-256 checked against the release checksum manifest. Positive/negative IaC, custom secret detection, hardened-container runtime checks, and CycloneDX + SPDX SBOM generation/structural validation passed on the GitHub-hosted Linux reference profile (2026-12-05) |
| Semgrep | SAST | Module 03: CLI **1.188.0** pinned; positive vulnerable-fixture and negative fixed-fixture scans passed on the GitHub-hosted Linux reference profile (Run #144, 2026-12-05); workstation compatibility is not certified |
| OWASP ZAP | DAST | Module 03: **2.17.1** stable Linux AMD64 image pinned to `zaproxy/zap-stable@sha256:5ca82326d46caeb263d64ace43af453219ba1c86375017d079b315680e24e2d7`; passive baseline CI integration passed in Run #146 (2026-12-05) |
| pip-audit | SCA | Module 03: CLI **2.10.1** pinned for CI positive/negative dependency scans; results and advisory database are time-dependent; workstation compatibility is not certified until pilot |
| CycloneDX / SPDX | SBOM | Trivy **0.77.0** generates CycloneDX JSON and SPDX JSON from the hardened SecureBank image; CI validates document identity and non-empty component/package inventories and records SHA-256 hashes (Run #152 passed, 2026-12-05) |
| Cosign | Artifact signing and verification | Module 04 CI: **3.1.6** pinned; Linux AMD64 binary SHA-256 verified against GitHub release asset digest; keyless blob signing and exact certificate identity/issuer verification (cryptographic workflow validation pending) |
| GitHub CLI | Artifact attestation verification | Module 04 CI: **2.106.1** pinned; Linux AMD64 archive SHA-256 verified against GitHub release asset digest; repository/workflow/source-ref constrained SLSA v1 verification (cryptographic workflow validation pending) |
| GitHub actions/attest | Build provenance | Module 04 CI: **v4.2.2** pinned to commit `4d101475d8b20a2381f78447822ac1eab6504dd8`; short-lived Sigstore identity and SLSA build provenance (cryptographic workflow validation pending) |
| Python application base | SecureBank sample app | `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |
| MkDocs Material | Learning portal | Pinned in requirements-docs.txt |

## Vulnerability database volatility
Trivy and other scanners consume evolving vulnerability data. A lab must not assert a fixed CVE count unless it uses a controlled fixture and pinned database snapshot. Prefer acceptance criteria based on report schema, severity handling, exit-code behavior and a documented finding selected for the lab.

## Module 02 scanner provenance
The CI workflow pins Trivy CLI 0.77.0 and verifies the downloaded Linux archive against the release checksum manifest. The manifest itself must be integrity-checked against the published release asset digest before treating this as a fully verified supply-chain chain of custody. Record the scanner version and vulnerability DB metadata for each scan. The vulnerability database remains mutable independently of the CLI.

The hardened sample image uses a digest-pinned Python base image. The intentionally weak starter image uses a floating tag only as a teaching anti-pattern and must never be promoted.

## Release manifest
Before a course release, add a machine-readable toolchain manifest containing exact tested versions, image digests, installation commands, validation date and known compatibility constraints. Until then, tool versions are not certified by this repository.


## Module 03 validation profile

The Academy quality workflow completed Run [#152](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47577619122) successfully on the GitHub-hosted Linux reference profile (2026-12-05). It passed strict documentation build, Vault E2E, Semgrep and pip-audit positive/negative fixtures with common finding-gate enforcement, OWASP ZAP 2.17.1 passive baseline against the loopback-only SecureBank fixture, Module 02 policy tests, Trivy IaC/secret/container checks, hardened-container runtime checks, CycloneDX and SPDX SBOM generation/structural validation, SHA-256 manifest generation and evidence archiving. This validates the automated CI profile only; Windows/WSL2 and Linux workstation pilots, instructor review, cohort feedback and learner cleanup verification remain release gates. Module 03 is VALIDATED (CI profile), not READY.

## Module 02 validation profile
Module 02 is **VALIDATED for the GitHub-hosted Linux CI reference profile** (2026-12-05). Run #129 passed strict MkDocs, source checks, Vault E2E, 11 deterministic policy tests, Trivy positive/negative IaC checks, the synthetic custom-secret positive test, and hardened Docker build/runtime checks (non-root UID 10001, read-only root filesystem, dropped capabilities, no-new-privileges and healthy endpoint). Four redacted evidence reports were archived. Trivy CLI 0.77.0 and vulnerability DB metadata were recorded; vulnerability findings are snapshot-dependent and not a fixed acceptance count. This status does not certify Windows/WSL2 or learner Linux workstations and does not make the module READY. No cloud apply or public target scan is part of the labs.

## Module 01 validation profile
The Academy quality workflow runs on GitHub-hosted `ubuntu-latest` and:
- validates the Compose model;
- records Docker Engine, Docker Compose and Vault versions;
- records the resolved Vault image digest;
- executes Vault deployment, stop/recovery, KV v2, AppRole, positive/negative authorization, policy Break/Fix, invalid SecretID rejection, application retrieval, token revocation and cleanup.

The GitHub runner profile is an automated reference environment. Before READY, run the same labs on a clean learner workstation (Windows/WSL2 and Linux) and record exact local versions and image digests.


## Module 04 cryptographic CI profile

The Module 04 supply-chain job pins Cosign 3.1.6, Trivy 0.77.0, GitHub CLI 2.106.1 and actions/attest v4.2.2 (commit-pinned). Cosign and GitHub CLI binaries are checked against the SHA-256 digests published for their exact GitHub release assets; Trivy is checked against its release checksum manifest and pinned manifest digest. The workflow signs the exported SecureBank image archive using keyless GitHub OIDC, verifies the exact workflow identity and issuer, tests tamper rejection, creates a GitHub SLSA provenance attestation, verifies repository/workflow/source-ref constraints, checks the provenance subject digest and source commit, and evaluates the release evidence policy. The signed object is an exported image archive, not an OCI registry manifest. Do not mark this profile validated until the complete job passes on the current branch head.
