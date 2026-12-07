# L05-02 — SecureBank End-to-End Delivery Capstone

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Advanced · **Duration:** 3–4 hours (to be measured)

## 1. Business Scenario

SecureBank is preparing a transaction API release. Engineering must demonstrate that source code, dependencies, container image, infrastructure, secrets, SBOM, signatures, provenance, VEX decisions, promotion and deployment are governed by one auditable release process. A successful build is not sufficient: the exact artifact deployed must be the artifact that passed all required checks.

## 2. Mission

Integrate Modules 01–04 and the Module 05 policy/evidence controls into one fail-closed release decision. Produce a verifiable evidence pack from protected source revision to deployed image digest. Reject any missing, stale, revoked, replayed, mismatched or unauthenticated evidence.

## 3. Learning Objectives

By the end of the capstone, learners can:
- compose secrets, SAST, SCA, container, IaC, SBOM, signing, provenance and deployment controls;
- distinguish build identity, artifact identity, promotion identity and runtime identity;
- bind source commit, image digest, SBOM, signature, provenance, VEX approval and deployment;
- apply Kubernetes admission and PostgreSQL fencing controls to release promotion;
- demonstrate fail-closed behavior, controlled exceptions, rollback and cleanup;
- explain the limits and residual risks of the evidence chain.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart LR
  SRC[Protected source commit] --> BUILD[Build and unit tests]
  BUILD --> SAST[SAST and SCA]
  SAST --> IMAGE[Hardened container]
  IMAGE --> SBOM[SBOM and risk policy]
  SBOM --> SIGN[Cosign signature]
  SIGN --> PROV[SLSA provenance]
  PROV --> VERIFY[Independent verification]
  VEX[Authenticated VEX approval] --> VERIFY
  VERIFY --> FENCE[PostgreSQL fenced promotion]
  FENCE --> K8S[Kubernetes admission]
  K8S --> DEPLOY[Digest-pinned Deployment]
  DEPLOY --> DAST[Isolated DAST retest]
  DAST --> EVID[Evidence pack and release decision]
```

Trust boundaries:
- Source and pull-request content are untrusted until reviewed and accepted by protected branch policy.
- Build workflow identity is distinct from developer identity and deployment identity.
- Registry artifacts, SBOMs, signatures, attestations and VEX approvals are separate evidence objects; each must bind to the same artifact digest.
- PostgreSQL promotion state and Kubernetes admission are enforcement points, not merely reporting systems.
- DAST is restricted to the ephemeral capstone target. Production and third-party targets are out of scope.

## 5. Prerequisites

Complete or review L01-01 through L04-04 and L05-01. Required knowledge: GitHub Actions, Docker, Kubernetes, Vault, SAST/SCA/DAST, CycloneDX/SPDX, Cosign, SLSA provenance, PostgreSQL fencing and admission policy.

Read the [Advanced VEX Trust and Release Promotion Engineering Reference](../../docs/vex-trust-and-release-promotion.md). The VEX reference is a Module 05 engineering prerequisite: understand authenticated approval, exact vulnerability/PURL/digest scope, expiry, revocation, anti-replay and promotion fencing before attempting the VEX-enabled capstone path.

## 6. Starter Environment

Use:
- `starter/capstone-manifest.template.json` — evidence contract template;
- `scripts/module-05/capstone_evidence_gate.py` — fail-closed evidence validator;
- `scripts/module-05/workflow_policy.py` — workflow security policy validator;
- Module 03 SAST/SCA/DAST fixtures and finding policy;
- Module 04 SBOM, risk, signature, provenance, VEX, PostgreSQL and Kubernetes assets;
- synthetic SecureBank source, image and evidence only.

Never insert real credentials, private keys, customer data or production artifacts.

## 7. LEARN — Release Assurance Model

A release evidence chain is only as strong as its weakest trust binding:
- A digest identifies bytes; it does not establish who built them.
- A signature proves a signer/key signed a payload under a trust model; it does not prove the artifact is safe.
- Provenance makes claims about source and builder; it must be cryptographically verified and constrained to the expected repository, workflow and revision.
- An SBOM inventories components; it does not guarantee completeness or absence of vulnerabilities.
- VEX changes the applicability decision for one scoped vulnerability; it does not erase scanner findings or authorize broad suppression.
- Fencing prevents stale/replayed promotion requests; Kubernetes admission independently enforces the deployment boundary.

The release gate must fail closed when any required identity, digest, expiry, revocation, authorization or evidence relationship is missing or inconsistent.

## 8. BUILD — Integrated Implementation

Execute the release path in this order:

1. Start from a protected source commit and record its full SHA.
2. Run unit tests and SAST; prove the vulnerable fixture is detected and the fixed fixture passes.
3. Run dependency SCA; prove the vulnerable dependency fixture fails and the patched baseline passes.
4. Build a minimal non-root container and verify its runtime identity.
5. Scan image and IaC; classify findings and document approved exceptions.
6. Generate CycloneDX and SPDX SBOMs for the same immutable image digest.
7. Apply vulnerability/license policy and validate the exact VEX approval scope.
8. Sign the exact artifact and produce provenance bound to the source revision and trusted build workflow.
9. Independently verify signer identity, issuer, provenance subject digest, source revision, workflow identity and SBOM policy.
10. Submit the promotion request through the PostgreSQL fencing gateway and effect receiver.
11. Verify Kubernetes admission accepts the receiver's valid digest-pinned Deployment and rejects unauthorized, mutable-image, digest-mismatch, lower-fence and scale requests.
12. Run DAST only against the ephemeral capstone target, remediate and retest.
13. Archive sanitized evidence and issue the release decision.

Do not bypass a gate to make the pipeline green. If a dependency or external service is unavailable, record BLOCKED with evidence.

## 9. VALIDATE — Automated Self-Check & Evidence Pack

Initialize your practice workspace and copy the template:

~~~bash
git checkout -b practice/L05-02
mkdir -p labs/L05-02-securebank-capstone/practice/evidence
cp labs/L05-02-securebank-capstone/starter/capstone-manifest.template.json \
  labs/L05-02-securebank-capstone/practice/capstone-manifest.json
~~~

Replace every placeholder with observed values and run the local grader:

~~~bash
python3 labs/L05-02-securebank-capstone/validation/verify.py --target practice
~~~

Expected output:

~~~text
[PASS] Task 1 — capstone_evidence_gate.py passes on practice/capstone-manifest.json
LAB SCORE: 1/1 PASS
~~~

The gate requires evidence for 13 controls: unit, SAST, SCA, container, IaC, SBOM, signature, provenance, promotion, deployment, admission, DAST and cleanup.

The validator must reject:
- missing or failed controls;
- absent, tampered or out-of-root evidence files;
- source repository or revision mismatch;
- artifact digest mismatch across SBOM, signature, provenance and deployment;
- signature without verified signer identity and issuer;
- promotion without request identity, idempotency and fencing evidence;
- expired, revoked, replayed or improperly scoped VEX approval;
- exceptions without owner, approver, rationale and unexpired timezone-aware expiry;
- incomplete cleanup evidence.

A successful validator result is not a release authorization by itself. The designated release authority must review the evidence and residual risk.

## 10. BREAK — Controlled Failure

Inject each fault independently in a disposable test branch or fixture:

| Injected fault | Expected gate |
|---|---|
| Vulnerable source fixture | SAST blocks |
| Vulnerable dependency fixture | SCA blocks |
| Mutable container tag | Image policy blocks |
| Critical/unknown SBOM component | Risk gate blocks unless a valid scoped exception applies |
| Signature from wrong identity | Signature verification blocks |
| Provenance source/workflow mismatch | Provenance verification blocks |
| VEX approval expired/revoked/replayed | VEX trust gate blocks |
| VEX PURL or digest mismatch | VEX scope gate blocks |
| Stale fencing token | Promotion/effect receiver rejects |
| Direct Deployment mutation | Admission rejects |
| Image digest differs from attested artifact | Admission rejects |
| DAST regression | Release gate blocks |
| Missing or tampered evidence file | Capstone evidence gate blocks |

Capture the exact rejection reason. Never mutate a signed artifact or real approval record and present it as authentic.

## 11. FIX — Diagnosis and Remediation

For every injected fault:
1. identify the failing control and exact evidence object;
2. distinguish the immediate symptom from the trust-boundary root cause;
3. remediate the source, dependency, artifact, policy or identity configuration;
4. rebuild/re-attest if artifact bytes changed;
5. regenerate all downstream evidence bound to the new digest;
6. rerun verification and promotion from the beginning;
7. prove that the negative case still fails and the repaired positive case succeeds.

A new artifact digest invalidates downstream evidence bound to the old digest. Do not reuse stale SBOM, signature, provenance, VEX or deployment evidence.

## 12. EXPLAIN — Engineering Reasoning

Defend the following decisions:
- Why are build, signing, promotion and runtime identities separated?
- Why must SBOM, signature, provenance, VEX and deployment bind to one immutable digest?
- Why is a VEX decision not equivalent to suppressing a scanner finding?
- How do PostgreSQL fencing and Kubernetes admission provide independent enforcement?
- Which controls are preventative, detective or evidentiary?
- What residual risks remain if the build workflow itself is compromised?
- What is the rollback strategy if a release is promoted but runtime validation fails?

## 13. CHALLENGE — Independent Engineering

Design a second release channel for a separate SecureBank service. It must:
- use a distinct protected workflow identity;
- enforce a different but explicit artifact promotion policy;
- reject cross-service artifact and VEX evidence reuse;
- support a time-bounded exception with named owner and approver;
- preserve anti-replay and monotonic fencing;
- produce positive, negative and recovery evidence;
- document residual risk and rollback.

Submit the manifest, policy, tests, evidence hashes and a short architecture decision record. Do not copy the reference solution before completing the challenge.

## 14. SOLUTION — Reference Implementation

The instructor reference is distributed across:
- `scripts/module-05/capstone_evidence_gate.py`;
- `scripts/module-05/workflow_policy.py`;
- Module 04 release policy, VEX approval registry, signature verification and promotion gateway;
- PostgreSQL migration and effect receiver assets;
- Kubernetes admission policy and deployment applier;
- the Academy integration workflows.

The GitHub-hosted workflow exercises positive/negative validator tests and a fail-closed CLI case. It does not independently prove that a learner completed the full multi-service capstone on a clean workstation.

## 15. CLEANUP

Stop local services, remove containers and volumes, delete temporary credentials, revoke test identities, remove temporary image tags and verify the Kind cluster and PostgreSQL service are removed. Retain only sanitized, hashed evidence. A cleanup failure blocks completion.

Never upload `.env`, tokens, private keys, raw Vault SecretID values, production credentials or confidential data.

## 16. Evidence Checklist

- [ ] Protected source repository, ref and full commit SHA recorded.
- [ ] Unit, SAST and SCA positive/negative evidence retained.
- [ ] Container and IaC scan results retained.
- [ ] Exact image digest recorded.
- [ ] CycloneDX and SPDX SBOMs generated and hashed.
- [ ] Vulnerability/license policy and VEX scope/approval verified.
- [ ] Cosign signer identity and OIDC issuer verified.
- [ ] Provenance subject digest, source revision and workflow identity verified.
- [ ] PostgreSQL promotion receipt and fencing evidence retained.
- [ ] Kubernetes admission accept/reject and Deployment digest evidence retained.
- [ ] DAST target scope, findings, remediation and retest retained.
- [ ] Capstone evidence gate positive/negative tests passed.
- [ ] Cleanup and revocation verified.
- [ ] Evidence files sanitized and SHA-256 manifest verified.
- [ ] Release decision and residual risks reviewed by an authorized owner.

## 17. Troubleshooting

| Symptom | Evidence | Likely root cause | Remediation |
|---|---|---|---|
| Evidence gate rejects a file | Manifest path and SHA-256 output | Missing, changed or out-of-root evidence | Restore exact evidence or regenerate from the verified run |
| Digest mismatch | Artifact/SBOM/signature/provenance digests | Artifact changed after evidence generation | Rebuild and regenerate every downstream evidence object |
| Signature identity rejected | Certificate identity and issuer | Wrong repository/workflow/ref or issuer | Correct trust policy; never use broad identity wildcards |
| Provenance rejected | Subject/source/workflow fields | Builder or source revision mismatch | Rebuild from the protected intended revision |
| VEX approval rejected | Approval ID, scope, expiry, revocation state | Stale, replayed, revoked or mismatched approval | Obtain a new authenticated approval for exact scope |
| Promotion rejected | Request ID and fencing token | Duplicate, stale or non-monotonic request | Use a new authorized request and monotonic fence |
| Kubernetes admission rejects Deployment | Admission response and object digest | Unauthorized writer, mutable tag or digest mismatch | Route through the authorized receiver with exact digest |
| DAST cannot reach target | App health and scanner logs | Ephemeral target/network mismatch | Verify isolated network and local target; never scan a public endpoint |
| Cleanup fails | Container/volume/cluster inventory | Resource lifecycle step omitted | Remove lab-created resources and rerun cleanup verification |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** The Academy workflows execute the component-level integration on ephemeral Actions VMs. The L05-02 evidence-gate workflow validates artifact/source binding, tamper and path-traversal rejection, exception expiry and fail-closed CLI behavior. The Module 04 integration workflow validates PostgreSQL fencing and Kubernetes admission/RBAC against ephemeral services. Record the exact workflow URLs and commit SHA; these are G2 component/integration results, not a full learner workstation pass.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Record snapshot IDs, OS/build, architecture, Docker/Kubernetes/PostgreSQL/Python/tool versions, exact commit, source and image digests, all positive/negative gates, recovery, evidence hashes and cleanup. Where a component is not supported on one platform, record the precise limitation and seek an explicit scoped exception; do not claim full cross-platform validation.

Use the L00-01 evidence helpers for host inventory. Run all capstone services and controls from the beginning on each snapshot; do not carry artifacts or state between profiles unless they are explicit, hashed inputs. Until both clean profiles pass and the full evidence pack is retained, keep this capstone BUILDING.
 
### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 1/1 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L05-02/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

All mandatory controls have traceable PASS results or an explicitly approved, time-bounded exception; the deployed artifact is the exact digest that was scanned, signed and attested; VEX and promotion decisions are authenticated and replay-resistant; negative cases are rejected; evidence is sanitized and hashed; cleanup succeeds; both clean workstation VM profiles pass; and the learner defends the architecture and residual risks.
