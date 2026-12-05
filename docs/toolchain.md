# Toolchain and Compatibility Policy

## Policy
A course toolchain is a tested compatibility set, not a list of latest-version guesses. Each release must record the operating system, tool version, installation source, checksum or provenance where practical, and validation date.

## Core tools
| Tool | Purpose | Initial policy |
|---|---|---|
| Git | Source control | Supported current stable release |
| Docker Engine/Desktop | Local container runtime | Pin tested release in each lab release |
| Docker Compose v2 | Multi-container orchestration | Verify plugin availability |
| HashiCorp Vault | Secrets management | Module 01 baseline: `hashicorp/vault:2.2.2`; verify the image digest in CI and pilot before READY |
| Trivy | Vulnerability, secret and misconfiguration scanning | Pin tested release and record DB metadata |
| Semgrep | SAST | Pin tested CLI and rule set |
| OWASP ZAP | DAST | Pin tested image/version; target isolated app only |
| CycloneDX / SPDX tooling | SBOM | Record generator and format versions |
| Cosign | Artifact signing and verification | Pin tested version and key/identity model |
| MkDocs Material | Learning portal | Pinned in requirements-docs.txt |

## Vulnerability database volatility
Trivy and other scanners consume evolving vulnerability data. A lab must not assert a fixed CVE count unless it uses a controlled fixture and pinned database snapshot. Prefer acceptance criteria based on report schema, severity handling, exit-code behavior and a documented finding selected for the lab.

## Release manifest
Before a course release, add a machine-readable toolchain manifest containing exact tested versions, image digests, installation commands, validation date and known compatibility constraints. Until then, tool versions are not certified by this repository.