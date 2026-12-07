# Practical Labs

The lab catalogue is the executable core of D2AI-SEC-101. Each lab follows the [Data2AI Lab Standard](../docs/lab-standard.md) and [Lab Template](../docs/lab-template.md).

## Lab catalogue

| ID | Lab | Capability | Status |
|---|---|---|---|
| L00-01 | Workstation readiness and Docker preflight | Environment engineering | VALIDATED — GitHub ubuntu-24.04 VM |
| L00-02 | Map software delivery trust boundaries | STRIDE threat modeling | VALIDATED — GitHub ubuntu-24.04 VM |
| L01-01 | Deploy Vault in an isolated lab | Vault operations | VALIDATED — GitHub ubuntu-24.04 VM |
| L01-02 | Configure authentication, policies and KV | Secrets access control | VALIDATED — GitHub ubuntu-24.04 VM |
| L01-03 | Integrate an application with Vault | Runtime secret retrieval | VALIDATED — GitHub ubuntu-24.04 VM |
| L02-01 | Scan and triage a container image | Trivy image/filesystem/secret scanning | VALIDATED — GitHub ubuntu-24.04 VM |
| L02-02 | Harden the SecureBank container | Dockerfile and runtime hardening | VALIDATED — GitHub ubuntu-24.04 VM |
| L02-03 | Scan Terraform and Kubernetes IaC | Misconfiguration detection | VALIDATED — GitHub ubuntu-24.04 VM |
| L03-01 | Detect and remediate insecure source patterns | SAST | VALIDATED — GitHub ubuntu-24.04 VM |
| L03-02 | Analyze vulnerable dependencies | SCA | VALIDATED — GitHub ubuntu-24.04 VM |
| L03-03 | Run DAST against an isolated training application | DAST | VALIDATED — GitHub ubuntu-24.04 VM |
| L04-01 | Generate and inspect CycloneDX and SPDX SBOMs | SBOM | VALIDATED — GitHub ubuntu-24.04 VM |
| L04-02 | Sign and verify a container artifact | Artifact integrity | VALIDATED — GitHub ubuntu-24.04 VM |
| L04-03 | Inspect provenance and attestations | Supply chain assurance | VALIDATED — GitHub ubuntu-24.04 VM |
| L04-04 | Kubernetes promotion admission and least privilege | Kubernetes API admission, fencing and RBAC | VALIDATED — GitHub ubuntu-24.04 / Kind Kubernetes 1.30 |
| L05-01 | Build a secure CI/CD pipeline with policy gates | Workflow security policy | VALIDATED — GitHub ubuntu-24.04 VM |
| L05-02 | Capstone: SecureBank software delivery | Evidence integrity and artifact binding | VALIDATED — GitHub ubuntu-24.04 gate; full integrated capstone BUILDING |

## Runtime validation baseline

The authoritative automated execution environment is the disposable GitHub-hosted Actions VM. No learner-owned VM or self-hosted runner is required.

- Modules 01–03 passed the Academy Quality GitHub-hosted Ubuntu 24.04 runtime profile in [Run #47827375706](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47827375706).
- Module 04 passed SBOM, signing, provenance and PostgreSQL integration in the same Academy Quality run, plus real Kubernetes 1.30 admission/RBAC in [Kind Run #47828241641](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828241641).
- Module 05 L05-01 and L05-02 evidence gates passed on GitHub-hosted Ubuntu 24.04. The integrated cross-module release orchestration remains BUILDING.
- Windows VEX registry tests run on GitHub-hosted Windows; this is not a claim that every lab has a Windows/WSL2 validation pass.

Individual labs are VALIDATED only for the runner profile and runtime scenarios recorded in their evidence. Course READY status still requires instructor review, learner challenge review and a cohort pilot.
