# L05-02 — SecureBank End-to-End Delivery Capstone

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Advanced · **Duration:** 3–4 hours (to be measured)

## 1. Business Scenario

SecureBank is preparing a transaction API release. Engineering must demonstrate that source code, dependencies, container image, infrastructure, secrets, SBOM, signatures, provenance, VEX decisions, promotion and deployment are governed by one auditable release process. A successful build is not sufficient: the exact artifact deployed must be the artifact that passed all required checks.

> **Release project — Phase 5/5 — Secure pipeline & release.** The release decision: assemble every phase's real evidence into `capstone-manifest.json` — 13 controls, all bound to one artifact digest — and let the gate decide. **In:** all artifacts Phases 0-4 produced. **Out:** the auditable release evidence pack + go/no-go decision the release authority signs off. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Integrate Modules 01–04 and the Module 05 policy/evidence controls into one fail-closed release decision. Produce a verifiable evidence pack from protected source revision to deployed image digest. Reject any missing, stale, revoked, replayed, mismatched or unauthenticated evidence.

> **You will produce:** `practice/evidence/` (13 control-evidence files), `practice/capstone-manifest.json` (bound to one artifact digest), `practice/validation-evidence.txt` (gate output).

> **Depends on:** every prior lab — this is the integration gate. Source revision, image digest, SBOM hashes, signature and provenance must all resolve to *one* immutable artifact.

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

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant G as Gates (unit/sast/sca)
    participant I as Image
    participant SC as Supply chain (sbom/sign/prov)
    participant K as K8s + admission
    participant M as capstone-manifest.json
    Dev->>G: pre-build controls → PASS
    G->>I: build + container scan
    I->>SC: sbom + signature + provenance
    SC->>K: promotion → admission → deploy
    K->>K: dast + cleanup
    Dev->>M: every control status + evidence sha256
    M-->>Dev: defensible release
```

A release evidence chain is only as strong as its weakest trust binding:
- A digest identifies bytes; it does not establish who built them.
- A signature proves a signer/key signed a payload under a trust model; it does not prove the artifact is safe.
- Provenance makes claims about source and builder; it must be cryptographically verified and constrained to the expected repository, workflow and revision.
- An SBOM inventories components; it does not guarantee completeness or absence of vulnerabilities.
- VEX changes the applicability decision for one scoped vulnerability; it does not erase scanner findings or authorize broad suppression.
- Fencing prevents stale/replayed promotion requests; Kubernetes admission independently enforces the deployment boundary.

The release gate must fail closed when any required identity, digest, expiry, revocation, authorization or evidence relationship is missing or inconsistent.

## 8. BUILD — Integrated Implementation

Do not bypass a gate to make the pipeline green. If a dependency or external service is unavailable, record BLOCKED with evidence.

### Task 1 — Initialize `practice/` and record the protected source identity

- **Working directory:** repository root
- **Target files:** `practice/capstone-manifest.json`, `practice/evidence/source.txt` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L05-02 2>/dev/null || git switch practice/L05-02   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence"
git rev-parse HEAD | tee "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence/source.txt"
```

<details>
<summary>Watch the stack — Portainer web UI (optional)</summary>

```bash
# module-01-vault ships Portainer; any other lab uses start-or-create:
docker start data2ai-portainer 2>/dev/null || docker run -d --name data2ai-portainer --restart unless-stopped \
  -p 9000:9000 -p 9443:9443 -v /var/run/docker.sock:/var/run/docker.sock:ro -v portainer-data:/data \
  portainer/portainer-ce:lts --http-enabled
  docker logs data2ai-portainer 2>&1 | grep setup_token   # required at first login
  hostname -I | cut -d" " -f1   # VM IP for host-browser access
```

Open `https://localhost:9443` inside the VM or `https://<vm-ip>:9443` from the host (IP shown above; self-signed — accept the warning). Live `localhost` alternative: `vagrant ssh devsec -- -L 9443:localhost:9443`. At first login, paste the `setup_token` printed above, then create the admin password. Every lab container is under **Home -> local**.

</details>

> **First login?** Get the setup token: `docker logs data2ai-portainer 2>&1 | grep setup_token`


Create `practice/capstone-manifest.json` — copy this template (you fill every `NOT_RUN`/`null`/`""` field task by task):

```json
{
  "schema_version": 1,
  "source": {
    "repository": "Data2AI-SARL/securebank",
    "revision": "<full-40-character-commit-sha>"
  },
  "artifact": {
    "name": "securebank-api",
    "digest": "sha256:<64-lowercase-hex>"
  },
  "controls": {
    "unit": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "sast": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "sca": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "container": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "iac": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "sbom": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>"
    },
    "signature": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "verified": false, "signer_identity": "", "issuer": ""
    },
    "provenance": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "source_revision": "<same-source-commit-sha>",
      "verified": false, "builder_identity": "",
      "source_repository": "Data2AI-SARL/securebank"
    },
    "promotion": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "promotion_request_uid": "", "idempotency_key": "", "fencing_token": 0
    },
    "deployment": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "namespace": "", "deployment_name": "", "image_digest": "sha256:<same-artifact-digest>"
    },
    "admission": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>"
    },
    "dast": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "target": "", "tested_artifact_digest": "sha256:<same-artifact-digest>",
      "result": "NOT_RUN"
    },
    "cleanup": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null }
  }
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/capstone-manifest.json"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/capstone-manifest.json")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made template instead of pasting</summary>

The starter has identical content formatted one-key-per-line — pick whichever is easier to edit:

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/starter/capstone-manifest.template.json" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/capstone-manifest.json"
```

</details>

Record the full 40-char commit SHA — the manifest `source.revision` must match it exactly.

### Task 2 — Pre-build controls: unit, SAST, SCA

- **Target files:** `practice/evidence/unit-tests.txt`, `sast.txt`, `sca.txt`

Run the course test suite on a pristine checkout (your filled `practice/` dirs break the grader-lifecycle invariant by design), plus the L03-01 SAST and L03-02 SCA gates:

```bash
git clone -q ~/DevSecOps-courses /tmp/pristine-repo && cd /tmp/pristine-repo
python3 -m unittest discover -s tests 2>&1 | tail -4 | tee ~/DevSecOps-courses/labs/L05-02-securebank-capstone/practice/evidence/unit-tests.txt
cd ~/DevSecOps-courses
# SAST (L03-01): fixture triggers rule, practice/app.py is clean
# SCA (L03-02): urllib3 1.25.8 -> ~20 advisories; 2.8.0 -> clean
```

Summarize each result (tool, version, before/after counts) into the three evidence files.

### Task 3 — Artifact controls: container, IaC, SBOM

- **Target files:** `practice/evidence/container.txt`, `iac.txt`, `sbom-risk-decision.json`

Verify the hardened image's runtime identity, rescan the L02-03 remediated IaC, and rerun the L04-01 SBOM gate — all bound to one image:

```bash
docker run --rm --read-only --cap-drop ALL securebank-api:hardened-ci id 2>/dev/null || true
cp "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence"/
```

### Task 4 — Trust controls: signature, provenance

- **Target files:** `practice/evidence/signature-verify.txt`, `provenance-evidence.json`

Reuse the verified outputs — never fabricate a verification that did not run:

```bash
cp "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/verification-evidence.txt" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence/signature-verify.txt"
cp "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-evidence.json" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence"/
```

### Task 5 — Promotion & runtime controls: promotion, deployment, admission, DAST

- **Target files:** `practice/evidence/promotion.txt`, `deployment.txt`, `admission.txt`, `dast-zap.json`

Record the L04-04 fenced request (uid + idempotency + monotonic token), the admission allow/deny matrix, and a real ZAP baseline against the running image:

```bash
docker run -d --name capstone-target --read-only --cap-drop ALL -p 8080:8080 securebank-api:hardened-ci
docker run --rm --network host -v "$PWD/labs/L05-02-securebank-capstone/practice/evidence:/zap/wrk:rw" \
  ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t http://localhost:8080/health -J dast-zap.json 2>&1 | tail -4
```

DAST is restricted to this ephemeral loopback target — never scan a public endpoint.

### Task 6 — Cleanup, manifest, release decision

- **Target files:** `practice/evidence/cleanup.txt`, `practice/capstone-manifest.json`

Remove all capstone resources, write the cleanup record, then fill `capstone-manifest.json`: every `evidence_sha256` = `sha256sum` of the corresponding file; every artifact-bound control binds to `artifact.digest`; `source.repository`/`revision`, `signer_identity`, `builder_identity` and `issuer` must be internally consistent:

```bash
kind delete cluster --name l04-04 2>/dev/null; docker rm -f capstone-target
cd "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence" && sha256sum * && cd -
```

## 9. VALIDATE — Automated Self-Check & Evidence Pack

**Knowledge check** — answer before grading:
1. Why does changing *one byte* of an evidence file fail the gate even when the control genuinely passed?
2. Which two manifest fields must the `provenance` and `deployment` controls agree on for the chain to bind?

Run the local grader:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/validation-evidence.txt"
```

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
