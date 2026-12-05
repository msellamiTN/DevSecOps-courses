# Toolchain and Compatibility Policy

## Policy
A course toolchain is a tested compatibility set, not a list of latest-version guesses. Each release must record the operating system, tool version, installation source, checksum or provenance where practical, and validation date.

## Core tools
| Tool | Purpose | Initial policy |
|---|---|---|
| Git | Source control | CI reference: 2.56.1 (2026-12-05) |
| Docker Engine/Desktop | Local container runtime | CI reference: Docker Engine 29.4.2 (2026-12-05); learner workstation compatibility remains a pilot gate |
| Docker Compose | Multi-container orchestration | CI reference: v5.1.3 (2026-12-05); learner workstation compatibility remains a pilot gate |
| HashiCorp Vault | Secrets management | Module 01 baseline: `hashicorp/vault:2.2.2@sha256:dfa48c2fa2b0099ccb47681ec5c4804bf5aec9d6879ecfee07ad4b92a5427ad6`; resolved image digest captured and validated on the CI Linux runner |
| Trivy | Vulnerability, secret and misconfiguration scanning | Module 02: BUILDING; select and pin a tested release before CI scanner validation; record DB metadata and provenance |
| Semgrep | SAST | Pin tested CLI and rule set |
| OWASP ZAP | DAST | Pin tested image/version; target isolated app only |
| CycloneDX / SPDX tooling | SBOM | Record generator and format versions |
| Cosign | Artifact signing and verification | Pin tested version and key/identity model |
| Python application base | SecureBank sample app | `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |
| MkDocs Material | Learning portal | Pinned in requirements-docs.txt |

## Vulnerability database volatility
Trivy and other scanners consume evolving vulnerability data. A lab must not assert a fixed CVE count unless it uses a controlled fixture and pinned database snapshot. Prefer acceptance criteria based on report schema, severity handling, exit-code behavior and a documented finding selected for the lab.

## Release manifest
Before a course release, add a machine-readable toolchain manifest containing exact tested versions, image digests, installation commands, validation date and known compatibility constraints. Until then, tool versions are not certified by this repository.

## Module 02 validation profile

Module 02 currently contains specifications and local synthetic fixtures. Trivy CLI version, installation source, DB metadata policy, Docker image pins and scanner rule coverage must be certified before the module can be marked VALIDATED. The starter Dockerfile is intentionally weak and uses a floating base tag for teaching; it is not a production image. No cloud apply or public target scan is part of the labs.

## Module 01 validation profile

The Academy quality workflow runs on GitHub-hosted `ubuntu-latest` and:
- validates the Compose model;
- records Docker Engine, Docker Compose and Vault versions;
- records the resolved Vault image digest;
- executes Vault deployment, stop/recovery, KV v2, AppRole, positive/negative authorization, policy Break/Fix, invalid SecretID rejection, application retrieval, token revocation and cleanup.

The GitHub runner profile is an automated reference environment. Before READY, run the same labs on a clean learner workstation (Windows/WSL2 and Linux) and record the exact local versions and image digests.
