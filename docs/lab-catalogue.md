# Lab Catalogue

The authoritative lab specifications and executable assets live in the repository under [`labs/`](../labs/). All runtime evidence below comes from disposable GitHub-hosted Actions VMs or recorded clean-workstation profiles; no learner-owned VM or self-hosted runner is required.

## Parcours formation — 08/12 → 10/12 (labs retenus)

Only these labs are on the 3-day track — every one maps to the program objectives (Vault, Trivy, SAST/DAST, supply chain/SBOM) and drops verbatim into a GitHub Actions step or Jenkins `sh`:

| Day | Lab | Pipeline step it teaches |
|---|---|---|
| 08/12 | L00-01 → L00-04 | Foundations — environment, signed git, container basics |
| 09/12 | L01-01, L01-04 | `vault read database/creds/…` — short-lived CI credentials |
| 09/12 | L02-01, L02-02 | `trivy image --exit-code 1` + digest-pinned `docker build` — L02-02 extends L00-04: *run* non-root → *harden* (pin, chown, healthcheck, restricted runtime) and produce the release artifact J3 signs |
| 10/12 | L03-01 | `semgrep scan --config auto --error` (SAST) |
| 10/12 | L03-03 | `zap-baseline.py -t <target>` (DAST) |
| 10/12 | L04-01 | `trivy fs --format cyclonedx` (SBOM) |
| 10/12 | L05-01 | `secure-pipeline.yml` — the assembled workflow itself |
| 10/12 | L04-02 (stretch) | `cosign sign $IMAGE@$DIGEST` |

All other module labs remain in the repository for self-paced follow-up — collapsed under « Other labs » below.

## Module 00 — Foundations

- [L00-01 — Workstation Readiness and Docker Preflight](../labs/L00-01-workstation-readiness) — [GitHub VM Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642), PASS: Docker runtime, Break/Fix, recovery and hashed evidence. Also PASS on `WS-WIN11-HYPERV-VAGRANT` (3/3).
- [L00-02 — SecureBank Software Delivery Threat Modeling](../labs/L00-02-threat-modeling) — [GitHub VM Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681), PASS: STRIDE positive/negative fixtures, five tests and evidence artifact.
- [L00-03 — Signed Git and Secret-Scanning Hooks](../labs/L00-03-secure-git) — [GitHub VM Run #47934335396](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934335396), PASS: Data2AI secret rule, clean rescan, pre-commit block, signed commit, grader 4/4. Also PASS on `WS-WIN11-HYPERV-VAGRANT` (4/4).
- [L00-04 — Fil-Rouge App in a Non-Root Container](../labs/L00-04-container-fil-rouge) — [GitHub VM Run #47934924578](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934924578), PASS: root-default negative case, non-root UID 10001, healthy endpoint, restricted runtime, cleanup, grader 5/5. Also PASS on `WS-WIN11-HYPERV-VAGRANT` (5/5).

## Module 01 — Secrets Management

- [Module 01 specification](module-01-vault-secrets.md)
- [L01-01 — Vault Deployment](../labs/L01-01-vault-deployment)
- [L01-04 — Dynamic Database Secrets with TTL](../labs/L01-04-dynamic-secrets)

<details>
<summary>Other labs — outside the 3-day track</summary>

- [L01-02 — AppRole and Policies](../labs/L01-02-vault-approle-policy)
- [L01-03 — Application Integration](../labs/L01-03-vault-app-integration)

</details>
  - [Guide en français](https://github.com/msellamiTN/DevSecOps-courses/blob/main/labs/L01-04-dynamic-secrets/README-fr.md)
- **GitHub VM validation:** [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) — all three labs passed on ubuntu-24.04, including AppRole authorization, invalid credential rejection, application secret retrieval/redaction and non-root runtime.

## Module 02 — Container & IaC Security

- [Module 02 specification](module-02-container-iac-security.md)
- [L02-01 — Container Scanning](../labs/L02-01-container-scanning)
- [L02-02 — Container Hardening](../labs/L02-02-container-hardening)

<details>
<summary>Other labs — outside the 3-day track</summary>

- [L02-03 — IaC Security](../labs/L02-03-iac-security)
- [L02-04 — Scan Exception Governance](../labs/L02-04-scan-exceptions)

</details>
- [Instructor guide](https://github.com/msellamiTN/DevSecOps-courses/blob/main/instructor/module-02-facilitator-guide.md)
- **GitHub VM validation:** [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) — Trivy image/filesystem/secret scans, restricted container runtime, Terraform validation and Kubernetes security assertions passed.

## Module 03 — Application Security

- [Module 03 specification](module-03-application-security.md)
- [L03-01 — SAST with Semgrep](../labs/L03-01-sast-semgrep)
- [L03-03 — DAST with OWASP ZAP](../labs/L03-03-dast-zap)

<details>
<summary>Other labs — outside the 3-day track</summary>

- [L03-02 — Dependency and SCA review](../labs/L03-02-dependency-sca)
- [L03-04 — Findings Triage and OWASP ASVS Mapping](../labs/L03-04-findings-triage-asvs)

</details>
- [Instructor guide](https://github.com/msellamiTN/DevSecOps-courses/blob/main/instructor/module-03-facilitator-guide.md)
- **GitHub VM validation:** [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) — vulnerable/fixed Semgrep and pip-audit fixtures plus ZAP passive baseline on the ephemeral loopback target passed.

## Module 04 — Software Supply Chain Security

- [Module 04 specification](module-04-supply-chain.md)
- [L04-01 — SBOM generation and validation](../labs/L04-01-sbom-engineering)
- [L04-02 — Cosign signing and verification](../labs/L04-02-cosign-signing) — stretch

<details>
<summary>Other labs — outside the 3-day track</summary>

- [L04-03 — Provenance and attestations](../labs/L04-03-provenance-attestations)
- [L04-04 — Kubernetes Promotion Admission and Least-Privilege Enforcement](../labs/L04-04-kubernetes-promotion-admission)

</details>
- [Instructor guide](https://github.com/msellamiTN/DevSecOps-courses/blob/main/instructor/module-04-facilitator-guide.md)
- **SBOM/Cosign/provenance/VEX/PostgreSQL technical jobs:** [Academy Quality Run #47832093028](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832093028) — technical jobs passed; the overall run exposed strict documentation-link warnings, now corrected and being rerun.
- **Kind API-server admission/RBAC:** [Run #47832092716](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092716) — Kubernetes 1.30 CEL, valid/invalid Deployment admission, direct-writer denial, monotonic fencing, scale denial and least-privilege RBAC passed.
- **PostgreSQL-to-Kubernetes effect:** [Run #47832092958](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092958) — real PostgreSQL 16 + Kind API integration passed response-loss recovery, exact effect replay, stale fencing rejection, newer-token patch and cleanup.

## Module 05 — Secure CI/CD & Capstone

- [Module 05 specification](module-05-secure-cicd.md)
- [L05-01 — Secure CI/CD Pipeline Baseline](../labs/L05-01-secure-pipeline)

<details>
<summary>Other labs — outside the 3-day track</summary>

- [L05-02 — SecureBank End-to-End Delivery Capstone](../labs/L05-02-securebank-capstone)
- [L05-03 — Release Evidence Pack](../labs/L05-03-evidence-pack)
- [L05-04 — Policies as Code with OPA/Conftest](../labs/L05-04-policies-as-code)
- [L05-05 — Jenkins DevSecOps Pipeline (docker compose)](../labs/L05-05-jenkins-devsecops-pipeline)
- [L05-06 — GitLab CI DevSecOps Pipeline (SecureBank)](../labs/L05-06-gitlab-ci-pipeline)

</details>
- **L05-01 GitHub VM:** [Run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610) — secure/insecure workflow fixtures, injected regression, 18 tests and evidence artifact passed.
- **L05-02 GitHub VM:** [Run #47828759617](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759617) — 13 capstone evidence tests, fail-closed CLI and evidence artifact passed.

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

- [L06-01 — Gates for Agent-Generated Code](../labs/L06-01-agent-code-gates)
- [L06-02 — Agent Identity and Short-Lived Secrets](../labs/L06-02-agent-identity)
- [L06-03 — Agent Tool Gateway (Default Deny)](../labs/L06-03-tool-gateway)
- [L06-04 — AI Supply Chain: the Signed AI-BOM](../labs/L06-04-ai-supply-chain)
- [L06-05 — Secure AgentOps: DevSecOps for Autonomous AI Systems](../labs/L06-05-secure-agentops)
