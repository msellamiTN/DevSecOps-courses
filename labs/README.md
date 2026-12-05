# Practical Labs

The lab catalogue is the executable core of D2AI-SEC-101. Each lab must follow the [Data2AI Lab Standard](../docs/lab-standard.md) and the [Lab Template](../docs/lab-template.md).

## Planned lab catalogue

| ID | Lab | Capability | Status |
|---|---|---|---|
| L00-01 | Workstation readiness and Docker preflight | Environment engineering | SCAFFOLD |
| L00-02 | Map the software delivery trust boundaries | Threat modeling | SCAFFOLD |
| L01-01 | Deploy Vault in an isolated lab | Vault operations | VALIDATED |
| L01-02 | Configure authentication, policies and KV | Secrets access control | VALIDATED |
| L01-03 | Integrate an application with Vault | Runtime secret retrieval | VALIDATED |
| L02-01 | Scan and interpret a container image | Trivy image scanning | SCAFFOLD |
| L02-02 | Scan IaC and Kubernetes manifests | Misconfiguration detection | SCAFFOLD |
| L02-03 | Harden an image and enforce a vulnerability gate | Container hardening | SCAFFOLD |
| L03-01 | Detect and remediate insecure source patterns | SAST | SCAFFOLD |
| L03-02 | Analyze vulnerable dependencies | SCA | SCAFFOLD |
| L03-03 | Run DAST against an isolated training application | DAST | SCAFFOLD |
| L04-01 | Generate and inspect CycloneDX and SPDX SBOMs | SBOM | SCAFFOLD |
| L04-02 | Sign and verify a container artifact | Artifact integrity | SCAFFOLD |
| L04-03 | Inspect provenance and attestations | Supply chain assurance | SCAFFOLD |
| L05-01 | Build a secure CI/CD pipeline with policy gates | Pipeline engineering | SCAFFOLD |
| L05-02 | Capstone: SecureBank software delivery | Integrated engineering | SCAFFOLD |

Module 01 labs are VALIDATED against the GitHub Actions Linux reference profile. Windows/WSL2 and learner-workstation compatibility, instructor delivery and cohort pilot remain release gates for READY.
