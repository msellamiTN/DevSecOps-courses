# Lab Catalogue

The authoritative lab specifications and executable assets live in the repository under [`labs/`](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/).

## Current learner entry point

- **L00-01 GitHub VM validation:** [Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642) — Ubuntu 24.04 runtime, Docker Engine, Break/Fix, recovery and evidence artifact passed.

- [L00-01 — Workstation Readiness and Docker Preflight](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L00-01-workstation-readiness)
- [L00-02 — SecureBank Software Delivery Threat Modeling](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L00-02-threat-modeling)
- [L00-03 — Signed Git and Secret-Scanning Hooks](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L00-03-secure-git)
- [L00-04 — Fil-Rouge App in a Non-Root Container](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L00-04-container-fil-rouge)
- **L00-02 GitHub VM:** [Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681) — PASS, STRIDE positive/negative fixtures, five tests and evidence artifact.
- **L00-03 GitHub VM:** [Run #7](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934335396) — PASS, custom Data2AI secret rule, clean rescan, real pre-commit block, signed commit and grader 4/4.
- **L00-04 GitHub VM:** [Run #2](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934924578) — PASS, root-default negative case, non-root UID 10001, healthy endpoint, restricted runtime, cleanup and grader 5/5.
- [Module 01 — Vault Secrets Management](module-01-vault-secrets.md)
- [L01-01 — Vault Deployment](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L01-01-vault-deployment)
- [L01-02 — AppRole and Policies](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L01-02-vault-approle-policy)
- [L01-03 — Application Integration](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L01-03-vault-app-integration)
- [L01-04 — Dynamic Database Secrets with TTL](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L01-04-dynamic-secrets)

## Module 02 — BUILDING (CI passed; VM not run)

- [Module 02 specification](module-02-container-iac-security.md)
- [L02-01 — Container Scanning](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L02-01-container-scanning)
- [L02-02 — Container Hardening](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L02-02-container-hardening)
- [L02-03 — IaC Security](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L02-03-iac-security)
- [L02-04 — Scan Exception Governance](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L02-04-scan-exceptions)
- [Instructor guide](https://github.com/msellamiTN/DevSecOps-courses/blob/main/instructor/module-02-facilitator-guide.md)

## Module 03 — BUILDING (CI passed; VM not run)

- [Module 03 specification](module-03-application-security.md)
- [L03-01 — SAST with Semgrep](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L03-01-sast-semgrep)
- [L03-02 — Dependency and SCA review](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L03-02-dependency-sca)
- [L03-03 — DAST with OWASP ZAP](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L03-03-dast-zap)
- [L03-04 — Findings Triage and OWASP ASVS Mapping](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L03-04-findings-triage-asvs)
- [Instructor guide](https://github.com/msellamiTN/DevSecOps-courses/blob/main/instructor/module-03-facilitator-guide.md)

## Module 04 — BUILDING (CI passed; VM not run)

- [L04-04 — Kubernetes Promotion Admission and Least-Privilege Enforcement](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L04-04-kubernetes-promotion-admission)
- [Kind API-server admission/RBAC — Run #47828759683](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759683)

- [Module 04 specification](module-04-supply-chain.md)
- [L04-01 — SBOM generation and validation](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L04-01-sbom-engineering)
- [L04-02 — Cosign signing and verification](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L04-02-cosign-signing)
- [L04-03 — Provenance and attestations](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L04-03-provenance-attestations)
- [Instructor guide](https://github.com/msellamiTN/DevSecOps-courses/blob/main/instructor/module-04-facilitator-guide.md)

## Module 05 — BUILDING (CI passed; VM not run)

- **L05-01 GitHub VM:** [Run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610) — PASS, secure/insecure workflow fixtures, injected regression, 18 tests and evidence artifact.
- **L05-02 GitHub VM:** [Run #47828759617](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759617) — PASS, 13 capstone evidence tests, fail-closed CLI and evidence artifact.

- [Module 05 specification](module-05-secure-cicd.md)
- [L05-01 — Secure CI/CD Pipeline Baseline](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L05-01-secure-pipeline)
- [L05-02 — SecureBank End-to-End Delivery Capstone](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L05-02-securebank-capstone)
- [L05-03 — Release Evidence Pack](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L05-03-evidence-pack)
- [L05-04 — Policies as Code with OPA/Conftest](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L05-04-policies-as-code)

## Deck ↔ GitHub alignment

The instructor deck (`deck/DevSecOps Security Engineering.pdf`, FR, ~52 h) defines 24 labs (M00–M06). The repo implements them under `labs/` with the **SecureBank** reference app (the deck names its fil-rouge `d2-app`/`d2-notes` — same scenario role). Mapping:

| Deck lab | Deck title (FR) | GitHub lab | Status |
|---|---|---|---|
| 00.1 | Poste de travail vérifié (1 h) | L00-01 | Aligned |
| 00.2 | Git sécurisé — dépôt signé, gitleaks, pre-commit (1,5 h) | L00-03 | Aligned |
| 00.3 | Application fil rouge en conteneur (1,5 h) | L00-04 | Aligned |
| 00.4 | Modèle de menaces et ADR (2 h) | L00-02 | Aligned (+ ADR step to add) |
| 01.1 | Vault en local (1,5 h) | L01-01 | Aligned |
| 01.2 | Identités et politiques (2 h) | L01-02 | Aligned |
| 01.3 | Secrets dynamiques PostgreSQL (2 h) | L01-04 | Aligned |
| 01.4 | Intégration application + Vault Agent (2,5 h) | L01-03 | Partial — Vault Agent rotation not covered |
| 02.1 | Scanner une image (1,5 h) | L02-01 | Aligned |
| 02.2 | Durcir le Dockerfile (2,5 h) | L02-02 | Aligned |
| 02.3 | Scanner l'IaC (2,5 h) | L02-03 | Aligned |
| 02.4 | Gérer les exceptions (1,5 h) | L02-04 | Aligned |
| 03.1 | SAST Semgrep (3 h) | L03-01 | Aligned |
| 03.2 | SCA — `trivy fs` (2 h) | L03-02 (pip-audit) | Teach-both: deck variant noted in lab |
| 03.3 | DAST ZAP — scan **actif** (3 h) | L03-03 (passive baseline) | Teach-both: deck variant noted in lab |
| 03.4 | Triage + OWASP ASVS (2 h) | L03-04 | Aligned |
| 04.1 | Générer le SBOM — Syft (1,5 h) | L04-01 (Trivy) | Teach-both: deck variant noted in lab |
| 04.2 | Scanner le SBOM — Grype (1,5 h) | L04-01 (risk gate covers) | Teach-both: deck variant noted in lab |
| 04.3 | Signer l'image — Cosign keypair + registre `localhost:5000` (2,5 h) | L04-02 | Teach-both: deck variant noted in lab |
| 04.4 | Attester la provenance SLSA (2,5 h) | L04-03 | Aligned |
| — | (deck has no admission lab; Kyverno in challenge) | L04-04 (CEL VAP) | GitHub extension — teach-both: Kyverno noted |
| 05.1 | Pipeline de référence (3 h) | L05-01 | Aligned |
| 05.2 | Politiques as code — OPA/Conftest (2,5 h) | L05-04 | Aligned |
| 05.3 | Dossier de preuves (1,5 h) | L05-03 | Aligned |
| 05.4 | Projet final — d2-notes (5 h) | L05-02 (SecureBank capstone) | Aligned — different app name, same gate |
| 06.1 | Code généré par un agent (2 h) | L06-01 | Aligned |
| 06.2 | Identité et secrets d'agent (2 h) | L06-02 | Aligned |
| 06.3 | Passerelle d'outils (2,5 h) | L06-03 | Aligned |
| 06.4 | Supply chain IA — ASI04 (1,5 h) | L06-04 | Aligned |

**PLANNED** labs are tracked here, not yet scaffolded under `labs/`. When created they must follow `docs/lab-standard.md` (18 sections, fail-closed grader, evidence checklist, deck cross-reference).

## Module 06 — AI Agent Security (deck-only module, now on GitHub)

- [L06-01 — Gates for Agent-Generated Code](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L06-01-agent-code-gates)
- [L06-02 — Agent Identity and Short-Lived Secrets](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L06-02-agent-identity)
- [L06-03 — Agent Tool Gateway (Default Deny)](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L06-03-tool-gateway)
- [L06-04 — AI Supply Chain: the Signed AI-BOM](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L06-04-ai-supply-chain)
