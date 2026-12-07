# Scenario-Based Labs — The SecureBank Release Project

All 17 labs are **one continuous project**, not 17 isolated exercises. You play a DevSecOps engineer at **SecureBank**, a fictional financial-services company preparing to ship `securebank-api`, a transaction-processing microservice, from a protected source commit to a digest-pinned Kubernetes deployment.

Every lab is a **phase of that release**. Artifacts produced in earlier labs become inputs to later ones — the image you harden is the image you scan, SBOM, sign, attest, promote and deploy. If any phase's evidence doesn't bind to the exact same artifact digest, the release gate fails closed.

## The story

SecureBank's transaction API is ready for release. Regulators and the security team require proof that:

- the environment the build ran on is trustworthy and documented;
- no secret is baked into code, image layers or logs;
- the source, dependencies, image and infrastructure were scanned and remediated;
- the deployed bytes are the *exact* bytes that passed every check — bound by digest, signature and provenance;
- promotion is replay-resistant and only an authorized identity can mutate production;
- the whole chain produces an auditable evidence pack a release authority can review.

You deliver that proof, one phase at a time.

## The release pipeline — full picture

```mermaid
flowchart LR
  subgraph P0["Phase 0 — Foundations"]
    L001["L00-01 Workstation readiness"]
    L002["L00-02 Threat model"]
    L003["L00-03 Signed Git + hooks"]
    L004["L00-04 Fil-rouge container"]
  end
  subgraph P1["Phase 1 — Secrets at runtime"]
    L101["L01-01 Vault deploy"]
    L102["L01-02 AppRole + policy"]
    L103["L01-03 App integration"]
    L104["L01-04 Dynamic secrets"]
  end
  subgraph P2["Phase 2 — Build & harden the artifact"]
    L201["L02-01 Image scan"]
    L202["L02-02 Harden image"]
    L203["L02-03 IaC scan"]
    L204["L02-04 Exceptions"]
  end
  subgraph P3["Phase 3 — Application security testing"]
    L301["L03-01 SAST"]
    L302["L03-02 SCA"]
    L303["L03-03 DAST"]
    L304["L03-04 Triage + ASVS"]
  end
  subgraph P4["Phase 4 — Supply-chain trust"]
    L401["L04-01 SBOM"]
    L402["L04-02 Sign"]
    L403["L04-03 Provenance"]
    L404["L04-04 K8s admission"]
  end
  subgraph P5["Phase 5 — Pipeline & release"]
    L501["L05-01 Secure pipeline"]
    L503["L05-03 Evidence pack"]
    L504["L05-04 OPA/Conftest policies"]
    L502["L05-02 Capstone: one evidence pack"]
  end
  subgraph P6["Module 06 — AI agent security"]
    L601["L06-01 Agent PR gates"]
    L602["L06-02 Agent identity"]
    L603["L06-03 Tool gateway"]
    L604["L06-04 Signed AI-BOM"]
  end
  P0 --> P1 --> P2 --> P3 --> P4 --> P5 -.-> P6
```

## Phase map

| Phase | Real-world question | Labs | Hand-off artifact |
|---|---|---|---|
| 0 — Foundations | "Is the workstation even trustworthy to run tools?" | L00-01→L00-04 | Readiness report + threat model + signed-repo hygiene |
| 1 — Secrets | "How does the app get its DB credential without embedding it?" | L01-01→L01-03 | Least-privilege AppRole + runtime retrieval |
| 2 — Build & harden | "Is the artifact and its infrastructure safe to ship?" | L02-01→L02-04 | `securebank-api:hardened-ci` image + remediated IaC + governed exceptions |
| 3 — AppSec testing | "Do the code, deps and running app have exploitable flaws?" | L03-01→L03-04 | SAST/SCA/DAST findings + ASVS-mapped triage register |
| 4 — Supply-chain trust | "Are these the *exact* bytes that passed checks?" | L04-01→L04-04 | image.tar + SBOM + signature + provenance + admission policy |
| 5 — Release | "Can one gate decide go/no-go?" | L05-01→L05-04, L05-02 | `capstone-manifest.json` — the auditable release decision |
| 6 — AI agents | "What can the agent actually do?" | L06-01→L06-04 | Agent gates, identity, tool gateway, signed AI-BOM |

---

## Phase 0 — Foundations

**Situation:** a new engineer joins the release team. Before a single security tool runs, the workstation must be a documented, reproducible baseline — and before building defenses, the team must know what it's defending and against whom.

**The real use case:** onboarding onto a regulated engineering team; threat-modeling a delivery pipeline before writing controls.

```mermaid
flowchart LR
  W[Clean workstation] --> PF[Preflight: CLI vs daemon]
  PF --> R[Readiness report]
  R --> TM[STRIDE threat model]
  TM --> Gate[Machine-readable gate]
```

| Lab | What you do | Produces |
|---|---|---|
| **L00-01** | Install Docker CE + Compose on a clean host, prove CLI *and* daemon, break PATH/daemon and recover | `readiness-report.txt` |
| **L00-02** | Model assets, trust boundaries, STRIDE threats, risk scores for the SecureBank delivery pipeline | `threat-model.json` (validator-checked) |
| **L00-03** | Sign commits, install the gitleaks hook, catch a planted secret | `signing-evidence.txt` + scan reports |
| **L00-04** | Run the fil-rouge app in a non-root container with healthcheck | `run-evidence.txt` |

**Hand-off:** a proven workstation and the threat model that justifies every control in Phases 1–5.

---

## Phase 1 — Secrets at runtime

**Situation:** the API needs a database credential. Security policy forbids secrets in source, image layers, env files or logs — so the app must fetch it at runtime from Vault.

**The real use case:** machine-identity secret delivery to a workload — the pattern behind every Vault/SM/KeyVault integration.

```mermaid
flowchart LR
  V[Vault dev server<br/>loopback only] --> AR[AppRole:<br/>RoleID + 1-use SecretID]
  AR --> Policy[Least-privilege ACL:<br/>secret/data/securebank/db read]
  Policy --> App[Containerized app:<br/>login → read → revoke-self]
  App --> Out["Output: [REDACTED]"]
```

| Lab | What you do | Produces |
|---|---|---|
| **L01-01** | Run a disposable Vault container bound to loopback, prove health without leaking the root token | `compose-check.txt`, `vault-status.txt` |
| **L01-02** | Enable KV v2, write a narrow ACL, issue a one-use SecretID, prove allow *and* deny | `policy-check.txt`, `approle-check.txt` |
| **L01-03** | Implement AppRole login → KV read → `revoke-self` in a non-root read-only container | `app.py`, `app-output.txt` |
| **L01-04** | Mint expiring dynamic Postgres credentials; revoke and prove death | `database-role.sql` + lease evidence |

**Hand-off:** a running Vault and the credential files the app consumes — plus the habit that every secret access is authenticated, authorized and revoked.

---

## Phase 2 — Build & harden the artifact

**Situation:** the first image build runs as root on a fat base image, and the IaC opens `0.0.0.0/0` and a `privileged` pod. Before promotion, the artifact and its infrastructure must shrink to least privilege.

**The real use case:** hardening a container for production and fixing Terraform/K8s misconfigurations before deploy — the daily work of a platform-security engineer.

```mermaid
flowchart TD
  Base[python:3.12-slim<br/>digest-pinned] --> DF[Dockerfile:<br/>USER 10001 + read-only]
  DF --> Img["securebank-api:hardened-ci"]
  Img --> Scan[Trivy image scan]
  IaC[TF + K8s manifests] --> IacScan[Trivy config scan]
  IacScan --> Remediate[Narrow CIDR + restricted pod]
  Img --> Save["docker save →<br/>reports/securebank-image.tar"]
```

| Lab | What you do | Produces |
|---|---|---|
| **L02-01** | Trivy image/fs/secret scans, triage JSON reports into a summary | scan JSONs + `triage-summary.md` |
| **L02-02** | Pin base by digest, non-root UID 10001, health check, run read-only+cap-drop | `securebank-api:hardened-ci` |
| **L02-03** | Scan + remediate Terraform and K8s manifests | remediated `main.tf`, `deployment.yaml` |
| **L02-04** | Govern the residual findings: justified + approved + expiring exceptions | `exceptions.json` + `triage-note.md` |

**Hand-off:** `securebank-api:hardened-ci` and `reports/securebank-image.tar` — the exact artifact every later phase binds to.

---

## Phase 3 — Application security testing

**Situation:** before the image is trusted, its code, dependencies and runtime behavior are tested — static (source), composition (deps), dynamic (running app).

**The real use case:** the three control types every appsec pipeline runs — SAST, SCA, DAST — each finding triaged, remediated, retested.

```mermaid
flowchart LR
  Src[Source: f-string HTML sink] --> SAST[Semgrep rule]
  Deps[urllib3 1.25.8] --> SCA[pip-audit + Trivy]
  Run[Running server] --> DAST[ZAP passive baseline]
  SAST --> Fix1[html.escape]
  SCA --> Fix2[pin 2.8.0]
  DAST --> Fix3[security headers]
```

| Lab | What you do | Produces |
|---|---|---|
| **L03-01** | Write a Semgrep rule, detect the unsafe sink, remediate, retest | `practice/app.py` + custom rule |
| **L03-02** | Audit a vulnerable pin (21 advisories), bump to patched, document triage | `requirements.txt` + `triage-record.md` |
| **L03-03** | ZAP passive baseline on the vulnerable server, add headers + escaping, retest | `practice/server.py` + before/after scans |
| **L03-04** | Normalize all findings into one register, map each to an ASVS control | `findings-register.json` + `triage-summary.md` |

**Hand-off:** proof the artifact's *contents* were tested — the qualitative complement to Phase 4's *identity* proof.

---

## Phase 4 — Supply-chain trust

**Situation:** the hardest question: prove the deployed bytes are the exact bytes that passed every check — not "an image with the same tag". SBOM → signature → provenance → admission, each bound to one immutable digest.

**The real use case:** modern release assurance — SLSA provenance, Cosign keyless signing, VEX governance, and admission-time enforcement. This is what "supply chain security" means in production.

```mermaid
flowchart LR
  Tar["securebank-image.tar<br/>sha256:928e…"] --> SBOM[CDX + SPDX + sha256 sidecar]
  Tar --> Sig[Cosign sign-blob<br/>+ identity policy]
  Tar --> Prov[SLSA provenance<br/>parser + policy]
  Sig --> Rel[release-evidence.json]
  Prov --> Rel
  Rel --> K8S["Kind v1.30:<br/>VAP + RBAC admission"]
  K8S -->|receiver only| Dep[Digest-pinned Deployment]
  K8S -.deny.-> X[wrong identity /<br/>mutable tag /<br/>stale fence /<br/>scale]
```

| Lab | What you do | Produces |
|---|---|---|
| **L04-01** | Generate + hash-bind CycloneDX & SPDX for the image, run the vuln/license gate | cdx + spdx + `sbom.sha256` + risk decision |
| **L04-02** | Sign the exact tar with cosign (keyless CI or local keypair), verify + reject tamper | `signing-policy.json` + `Verified OK` |
| **L04-03** | Parse verified provenance, build `release-evidence.json`, enforce the release policy | `release-evidence.json` + `release-policy.json` |
| **L04-04** | Deploy CRD + RBAC + CEL VAPs on kind; prove receiver-only, digest-pinned, monotonic-fence writes | `deployment-probe.yaml` + live allow/deny matrix |

**Hand-off:** a fully attested, digest-bound artifact whose promotion is enforced at the API server — every piece of evidence the capstone binds.

---

## Phase 5 — Secure pipeline & the release decision

**Situation:** all controls exist. Now make the *pipeline itself* trustworthy — least-privilege tokens, pinned actions, separated PR trust — then assemble every phase's evidence into one fail-closed release manifest.

**The real use case:** hardening a GitHub Actions workflow against the classic real-world attacks (`pull_request_target` + write-all + mutable actions + secrets in shell), and issuing an auditable go/no-go.

```mermaid
flowchart TD
  WF["workflow_policy.py:<br/>no pull_request_target,<br/>no write-all, SHA-pinned,<br/>no secrets in run:"] --> M
  subgraph M["capstone-manifest.json — 13 controls"]
    C1[unit + sast + sca]
    C2[container + iac + sbom]
    C3[signature + provenance]
    C4[promotion + deployment + admission + dast]
    C5[cleanup]
  end
  M -->|all PASS, one digest| GO[Release decision]
  M -->|any missing/stale/<br/>mismatched evidence| NOGO["FAIL-closed REJECT"]
```

| Lab | What you do | Produces |
|---|---|---|
| **L05-01** | Remediate the deliberately-unsafe starter workflow; prove the validator rejects each weakened variant | `secure-pipeline.yml` + policy reports |
| **L05-03** | Collect artifacts into a digest-bound evidence pack | `evidence-index.json` + `manifest.md` |
| **L05-04** | Express deployment rules as Rego; prove fail on insecure, pass on secure | `securebank.rego` + conftest reports |
| **L05-02** | Assemble all 13 controls' real evidence into `capstone-manifest.json`; the gate verifies every digest/hash/identity binding | the release evidence pack + decision |

**End state:** a release decision backed by traceable evidence from protected commit to deployed digest — the deliverable a release authority signs off.

## The artifact chain that must never break

```mermaid
flowchart LR
  C["commit 9320386…"] --> Img["securebank-api:hardened-ci"]
  Img --> Tar["image.tar<br/>sha256:928e…"]
  Tar --> S[SBOM + signature + provenance]
  S --> Dep["Deployment @sha256:928e…"]
  Dep --> Man["capstone-manifest.json<br/>(all controls → one digest)"]
  Man --> Gate{"capstone_evidence_gate"}
  Gate -->|mismatch anywhere| R[REJECT]
  Gate -->|all bound| A["PROMOTE"]
```

This is why Phase ordering matters: change the image and **every** downstream object — SBOM, signature, provenance, deployment annotation, manifest — must be regenerated. Stale evidence is rejected, not grandfathered.

## Roles you play

| Phase | You are | Reviewer asks |
|---|---|---|
| 0 | New platform engineer | "Can I reproduce your environment?" |
| 1 | Secrets engineer | "Where does the credential live, and who can read it?" |
| 2 | Container security | "What's the blast radius if this app is compromised?" |
| 3 | AppSec engineer | "Show me the finding, the fix, and the retest." |
| 4 | Supply-chain engineer | "Prove these are the bytes we approved." |
| 5 | Release owner | "Why should I sign off?" |
