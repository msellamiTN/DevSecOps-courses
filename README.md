# DATA2AI Academy — DevSecOps Security Engineering

> **Unlock the power of your data with Data2AI**  
> **Decision Driven.**

[![Academy quality](https://github.com/msellamiTN/DevSecOps-courses/actions/workflows/academy-quality.yml/badge.svg)](https://github.com/msellamiTN/DevSecOps-courses/actions/workflows/academy-quality.yml)
[![Documentation](https://img.shields.io/badge/Academy-Documentation-teal)](https://msellamitn.github.io/DevSecOps-courses/)

> **Read less. Build more. Break it. Fix it. Explain it. Automate it. Defend it.**

This repository is the engineering workspace for **D2AI-SEC-101 — DevSecOps Security Engineering**. It follows the Data2AI Academy build-first, self-paced and evidence-driven course model.

## Course mission

Engineer a secure software delivery lifecycle by integrating secrets management, source and dependency analysis, container and IaC scanning, dynamic application testing, SBOM generation, artifact signing, provenance verification and policy-enforced CI/CD.

Learners do not study tools as isolated products. They build, validate, break, diagnose, repair, explain and defend an integrated delivery system.

## Academy engineering loop

`BUSINESS SCENARIO → REQUIREMENTS → ARCHITECTURE → THREAT MODEL → ADR → DESIGN → BUILD → VALIDATE → BREAK → DIAGNOSE → FIX → EXPLAIN → AUTOMATE → OPTIMIZE → DEFEND`

## Learning contract

Every major lab follows:

**LEARN → BUILD → VALIDATE → BREAK → FIX → EXPLAIN → CHALLENGE → SOLUTION → CLEANUP**

A completed lab requires evidence, not merely a successful command.

## Course map

| ID | Module | Core capability | Status |
|---|---|---|---|
| 00 | Academy & Security Engineering Foundations | Workstation, Git, containers, threat modeling | VALIDATED — GitHub-hosted Ubuntu 24.04 + WS-WIN11-HYPERV-VAGRANT (L00-01/03/04) |
| 01 | Secrets Management | Vault, identity, policies, rotation, workload integration | VALIDATED — GitHub-hosted Ubuntu 24.04 |
| 02 | Container & IaC Security | Trivy, image hardening, configuration scanning | VALIDATED — GitHub-hosted Ubuntu 24.04 |
| 03 | Application Security Engineering | Semgrep, pip-audit, ZAP, finding policy, CycloneDX/SPDX SBOM | VALIDATED — GitHub-hosted Ubuntu 24.04 |
| 04 | Software Supply Chain Security | SBOM, Trivy risk policy, Cosign signing, SLSA provenance, Kubernetes admission and RBAC | BUILDING — GitHub-hosted runtime evidence; current integrated-head rerun pending |
| 05 | Secure CI/CD & Capstone | Security gates, policy, evidence, release controls | VALIDATED — GitHub-hosted Ubuntu 24.04 |

See [the curriculum](docs/curriculum.md), [course specification](docs/course-specification.md), [learning architecture](docs/learning-architecture.md), and [assessment plan](docs/assessment-plan.md).

## Repository navigation

- `docs/` — course governance, learning design, standards and learner documentation.
- `modules/` — module-level learning materials.
- `labs/` — executable practical exercises.
- `scenarios/` — business scenarios and controlled failure catalog.
- `instructor/` — facilitation notes, rubrics and reference solutions.
- `scripts/` — environment, validation and cleanup automation.
- `.github/workflows/` — continuous quality checks and documentation publishing.

## Learner quick start

The course is under active construction. GitHub-hosted Actions runners are the disposable execution VMs used for the declared lab profiles. No learner-owned VM or self-hosted runner is required. Check each lab's exact workflow run and runner profile; do not infer Windows/WSL2 support from Linux results. Do not assume all labs or cloud integrations are ready until their individual status is explicitly marked VALIDATED or READY.

1. Read [course prerequisites](docs/prerequisites.md).
2. Review the [lab standard](docs/lab-standard.md).
3. Start with [L00-01 Workstation Readiness](labs/L00-01-workstation-readiness/README.md) and [L00-02 Threat Modeling](labs/L00-02-threat-modeling/README.md).
4. Inspect the GitHub Actions workflows and their uploaded evidence artifacts for the exact commit being reviewed.
5. Never use production credentials, production data or public targets in training exercises.

## Quality and status vocabulary

- **SCAFFOLD** — specification or documentation exists; executable delivery is incomplete.
- **BUILDING** — implementation and tests are in progress.
- **VALIDATED** — executable implementation, automated checks and operational scenarios pass on the lab's declared GitHub-hosted runner profile, with retained, sanitized evidence and verified cleanup. Windows/WSL2 compatibility is claimed only when those components are explicitly exercised.
- **READY** — learner, instructor, security, Break/Fix, Challenge, cleanup and publication gates pass.

No course or lab is READY based on documentation or syntax checks alone.

## Data2AI Academy references

This course adopts the engineering and instructional standards established in the [Data2AI Academy platform engineering course](https://github.com/msellamiTN/data2ai-terraform-azure-foundry), including its engineering loop, lab contract, evidence-first validation, controlled Break/Fix and release gates.

## License and use

Training materials are maintained for Data2AI Academy. Third-party tools, images, code samples and vulnerable training applications retain their respective licenses. See [NOTICE.md](NOTICE.md) before redistributing derived material.
