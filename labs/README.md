# Practical Labs

The lab catalogue is the executable core of D2AI-SEC-101. Each lab follows the [Data2AI Lab Standard](../docs/lab-standard.md) and [Lab Template](../docs/lab-template.md).

## Lab catalogue

| ID | Lab | Capability | Status |
|---|---|---|---|
| L00-01 | Workstation readiness and Docker preflight | Environment engineering | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L00-02 | Map software delivery trust boundaries | STRIDE threat modeling | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L01-01 | Deploy Vault in an isolated lab | Vault operations | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L01-02 | Configure authentication, policies and KV | Secrets access control | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L01-03 | Integrate an application with Vault | Runtime secret retrieval | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L02-01 | Scan and triage a container image | Trivy image/filesystem/secret scanning | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L02-02 | Harden the SecureBank container | Dockerfile and runtime hardening | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L02-03 | Scan Terraform and Kubernetes IaC | Misconfiguration detection | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L03-01 | Detect and remediate insecure source patterns | SAST | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L03-02 | Analyze vulnerable dependencies | SCA | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L03-03 | Run DAST against an isolated training application | DAST | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L04-01 | Generate and inspect CycloneDX and SPDX SBOMs | SBOM | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L04-02 | Sign and verify a container artifact | Artifact integrity | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L04-03 | Inspect provenance and attestations | Supply chain assurance | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L04-04 | Kubernetes promotion admission and least privilege | Kubernetes API admission, fencing and RBAC | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L05-01 | Build a secure CI/CD pipeline with policy gates | Workflow security policy | BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) |
| L05-02 | Capstone: SecureBank software delivery | Evidence integrity and artifact binding | VALIDATED — GitHub ubuntu-24.04 gate; full integrated capstone BUILDING |

## Runtime validation baseline

GitHub-hosted Actions runs are CI/runtime evidence, not substitutes for the required clean workstation VM matrix. Clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop snapshots remain NOT RUN.

- Modules 01–03 passed the Academy Quality GitHub-hosted Ubuntu 24.04 runtime profile in [Run #47827375706](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47827375706).
- Module 04 passed SBOM, signing, provenance and PostgreSQL integration in the same Academy Quality run, plus real Kubernetes 1.30 admission/RBAC in [Kind Run #47828241641](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828241641).
- Module 05 L05-01 and L05-02 evidence gates passed on GitHub-hosted Ubuntu 24.04. The integrated cross-module release orchestration remains BUILDING.
- Windows VEX registry tests run on GitHub-hosted Windows; this is not a claim that every lab has a Windows/WSL2 validation pass.

Do not promote a lab to VALIDATED until the declared clean VM matrix, operational checks, retained evidence and cleanup are complete. Existing GitHub-hosted results remain separately recorded as CI/runtime evidence.
