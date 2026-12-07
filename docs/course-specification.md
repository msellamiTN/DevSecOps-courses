# Course Specification — D2AI-SEC-101

## 1. Business need

Organizations need repeatable ways to reduce software delivery risk without turning security into a late-stage manual checkpoint. Engineers must understand how to integrate security controls into developer workflows, CI/CD pipelines, artifact repositories and runtime deployment.

## 2. Scope

### In scope

- DevSecOps principles and secure SDLC.
- Threat modeling and security control mapping.
- Secrets management with HashiCorp Vault.
- Container, filesystem, secret and IaC scanning with Trivy.
- SAST with Semgrep or an equivalent rules-based analyzer.
- SCA/dependency risk analysis.
- DAST with OWASP ZAP against an isolated training target.
- SBOM generation and analysis using CycloneDX and SPDX.
- Artifact signing and verification with Sigstore Cosign.
- Provenance and supply-chain integrity concepts, including SLSA and in-toto.
- CI/CD security gates, evidence collection and remediation workflow.
- Kubernetes deployment and admission-control extension.

### Out of scope for the core course

- Unauthorized testing of external systems.
- Production penetration testing.
- Enterprise Vault high-availability operations in full depth.
- Exhaustive exploit development.
- Legal certification or compliance attestation.
- Guaranteeing that a clean scan means software is secure.

## 3. Instructional sequence

| Module | Focus | Primary learner artifact |
|---|---|---|
| 00 | Foundations and threat modeling | Reproducible workstation and threat model |
| 01 | Secrets management | Application retrieves a secret without embedding it |
| 02 | Container and IaC security | Hardened image and actionable scan report |
| 03 | SAST, SCA and DAST | Security findings, triage and retest evidence |
| 04 | SBOM and supply chain | SBOM, signed artifact and verification evidence |
| 05 | Secure CI/CD | Integrated pipeline and capstone security case |

## 4. Teaching pattern

Each module combines concise conceptual instruction, instructor demonstration, guided lab, independent challenge, knowledge check and reflection. Practical work is the primary learning mechanism.

## 5. Delivery assumptions

- Automated lab validation runs on disposable GitHub-hosted Actions VMs (Ubuntu/Windows as required); no learner-owned VM or self-hosted runner is required. Learners may also reproduce labs locally for practice.
- Record exact GitHub runner label, image/OS build, architecture, tool versions, workflow URL and commit SHA for every runtime evidence bundle.
- Tool versions are pinned in the release toolchain manifest after compatibility testing.
- External vulnerability feeds can change; exercises requiring deterministic outcomes must use controlled fixtures.
- Cloud accounts are optional for the core local-first pathway and must have explicit cost and cleanup controls.

## 6. Acceptance criteria

The course can be promoted to READY only when:
- learning outcomes map to lessons, labs and assessments;
- every published lab meets the Data2AI Lab Standard;
- starter and reference solutions are independently tested;
- validation and cleanup are executable;
- controlled Break/Fix and independent Challenge are demonstrated;
- instructor materials and scoring rubrics exist;
- CI checks and documentation build pass;
- a pilot cohort has completed the target learning path and feedback is addressed.
