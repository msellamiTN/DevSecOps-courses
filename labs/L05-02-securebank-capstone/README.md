# L05-02 — SecureBank End-to-End Delivery Capstone

> **Status:** BUILDING · **Level:** Advanced · **Duration:** 3–4 hours (to be measured)

## 1. Business Scenario

SecureBank is preparing a transaction API release. The engineering team must demonstrate that source code, dependencies, container image, infrastructure, secrets, SBOM, signatures, provenance and deployment effects are controlled by one auditable delivery process.

## 2. Mission

Integrate the preceding Academy labs into a single evidence-backed release decision. A release is promotable only when required controls pass and the deployed artifact digest matches the verified release evidence.

## 3. Learning Objectives

- Compose security controls into a staged CI/CD workflow.
- Distinguish build identity, artifact identity, promotion identity and runtime identity.
- Preserve traceability from source commit to SBOM, image digest, signature, provenance and deployment.
- Demonstrate fail-closed behavior when a required security gate fails.
- Explain exceptions, residual risk, rollback and cleanup.

## 4. Target architecture

```mermaid
flowchart LR
  SRC[Protected source commit] --> BUILD[Build and unit tests]
  BUILD --> SAST[SAST and SCA]
  SAST --> IMAGE[Hardened container]
  IMAGE --> SBOM[SBOM and risk policy]
  SBOM --> SIGN[Cosign signature and provenance]
  SIGN --> VERIFY[Independent verification]
  VERIFY --> PROMOTE[PostgreSQL fenced promotion]
  PROMOTE --> K8S[Kubernetes admission and Deployment]
  K8S --> DAST[Isolated DAST retest]
  DAST --> EVID[Evidence bundle and release decision]
```

## 5. Prerequisites

Complete or review L01-01 through L04-03. Understand GitHub Actions, Docker, Kubernetes, Vault, SAST/SCA/DAST, SBOM, Cosign, PostgreSQL fencing and admission policy.

## 6. Build sequence

1. Start from a protected commit and record its full SHA.
2. Run source tests and SAST; prove a vulnerable fixture is detected and a fixed fixture passes.
3. Run dependency SCA; prove the vulnerable fixture fails and the baseline passes.
4. Build a non-root, minimal container and verify its runtime behavior.
5. Scan the image and IaC; classify findings and document exceptions.
6. Generate CycloneDX/SPDX SBOMs and validate hashes, component identity and policy.
7. Sign the exact image digest and produce provenance bound to the source revision and build workflow.
8. Independently verify signature, identity, provenance and SBOM policy before promotion.
9. Submit a promotion request through the PostgreSQL fencing gateway and effect receiver.
10. Verify Kubernetes admission accepts the receiver's valid Deployment and rejects unauthorized, mutable-image, digest-mismatch, lower-fence and scale requests.
11. Run DAST only against the ephemeral capstone target and retest after remediation.
12. Archive sanitized evidence and issue a release decision.

## 7. Break/Fix scenarios

| Injected fault | Expected gate |
|---|---|
| Vulnerable source fixture | SAST blocks |
| Vulnerable dependency fixture | SCA blocks |
| Mutable container tag | Image policy blocks |
| Critical SBOM component | Risk gate blocks unless valid exception |
| Signature from wrong identity | Signature verification blocks |
| Provenance source/workflow mismatch | Provenance verification blocks |
| Stale fencing token | Promotion/effect receiver rejects |
| Direct Deployment mutation | Admission rejects |
| Image digest differs from attested artifact | Admission rejects |
| DAST regression | Release gate blocks |

For each scenario, capture the exact rejection reason, remediate, rerun and prove recovery.

## 8. Evidence pack

Use `starter/capstone-manifest.template.json` as the starting contract. Replace every placeholder with observed values; never pre-fill PASS. The validator requires 13 controls: unit, SAST, SCA, container, IaC, SBOM, signature, provenance, promotion, deployment, admission, DAST and cleanup.

Run the evidence gate:

~~~bash
python scripts/module-05/capstone_evidence_gate.py \
  --manifest path/to/capstone-manifest.json \
  --evidence-root path/to/evidence
~~~

The gate fails closed when a control is missing/failed, an evidence file is absent or tampered, a path escapes the evidence root, a provenance revision or repository differs, a signature lacks verified signer identity/issuer, a promotion lacks request identity/idempotency/fencing, or a deployment/DAST result is not bound to the exact promoted image digest. Exceptions require an owner, approver, rationale and unexpired timezone-aware expiry. The GitHub VM workflow exercises positive/negative validator tests and a fail-closed CLI case.


The final pack must include source SHA, workflow run URLs, test logs, SAST/SCA/DAST reports, image digest, SBOMs and hashes, risk decision, signature verification, provenance verification, promotion receipt, Kubernetes Deployment state, admission rejection evidence, cleanup result and final release decision.

Do not copy credentials, tokens, private keys, raw SecretID values or confidential data into the pack.

## 9. GitHub-hosted VM execution

Latest successful run: [L05-02 GitHub VM #47828759617](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759617). 10 tests passed, including exact artifact binding, source-revision binding, evidence tamper detection, path traversal rejection and expired-exception rejection. The CLI also rejected an incomplete evidence pack with the expected fail-closed result.


Run the integrated controls on GitHub-hosted ephemeral VMs. The Academy Quality workflow executes Vault/Compose, Semgrep, pip-audit, Trivy, ZAP, container hardening and SBOM checks; the Module 04 integration workflow executes PostgreSQL fencing and Kubernetes 1.30 admission/RBAC against real ephemeral services. Link each workflow run and retain its artifact. These are actual runtime checks on GitHub-hosted VMs, not a claim of production readiness.

## 10. CLEANUP

Stop local services, remove containers and volumes, delete temporary credentials, revoke test identities and verify the Kind cluster and PostgreSQL service are removed by workflow cleanup. A cleanup failure blocks the capstone.

## Definition of Done

All mandatory gates have a traceable PASS or an explicitly approved, time-bounded exception; the artifact deployed is the exact digest that was scanned, signed and attested; negative cases are rejected; evidence is sanitized and hashed; cleanup succeeds; and the learner defends the architecture and residual risks.
