# Module 04 — Software Supply Chain Security
> **Status:** BUILDING (CI passed; VM not run). Historical GitHub-hosted SBOM, Cosign, provenance, VEX, PostgreSQL and Kubernetes results are G2 evidence on their recorded commits; the clean workstation matrix remains NOT RUN and current-head checks must pass before release.
 > **Status:** BUILDING (CI passed; VM not run) (CI passed; VM not run). Academy Quality [Run #47827375706](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47827375706) and Kind API-server admission/RBAC [Run #47828759683](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759683) passed. Instructor and cohort release gates remain open.

## Business scenario: SecureBank release integrity

SecureBank has passed source, dependency, IaC and container checks. The release team must answer four different questions before promotion:

1. What is inside the artifact? — SBOM inventory.
2. Which exact bytes are being promoted? — cryptographic digest.
3. Who or what signed those bytes? — signature and identity trust policy.
4. How were those bytes built? — provenance/attestation and trusted builder context.

Learners assemble a verifiable release bundle and deliberately test tampering, identity mismatch, stale inventory and missing provenance.

## Learning outcomes

Learners can:
- Explain the scope and limitations of CycloneDX and SPDX SBOMs.
- Generate SBOMs for a specific immutable artifact digest.
- Validate SBOM structure, inventory presence and sidecar hashes.
- Distinguish digest, signature, certificate identity, attestation and provenance.
- Sign and verify a container image with Cosign in a disposable lab.
- Inspect build provenance and evaluate builder/source/workflow claims.
- Enforce a promotion decision that fails closed when required evidence is missing or inconsistent.

## Scope and suggested timebox

**6 guided hours**, provisional until instructor and learner pilots.

| Segment | Duration | Evidence |
|---|---:|---|
| Supply-chain threat model and trust boundaries | 45 min | Threat scenarios and trust assumptions |
| SBOM semantics, CycloneDX and SPDX | 75 min | Two SBOMs and comparison notes |
| Digest and inventory validation | 60 min | Validation output and SHA-256 manifest |
| Cosign signing and verification | 90 min | Signature verification evidence |
| Provenance and attestations | 60 min | Provenance inspection record |
| Promotion policy and independent challenge | 60 min | Decision record, tamper test and cleanup |

## Reference architecture

~~~mermaid
flowchart LR
  Source[Reviewed source revision] --> Build[Isolated trusted build]
  Deps[Locked dependencies] --> Build
  Build --> Image[Immutable image digest]
  Image --> SBOM[CycloneDX + SPDX SBOM]
  Image --> Sign[Cosign signature]
  Build --> Prov[Build provenance attestation]
  SBOM --> Verify[Evidence verification policy]
  Sign --> Verify
  Prov --> Verify
  Image --> Verify
  Verify -->|All controls satisfied| Promote[Promotion / registry]
  Verify -->|Missing, invalid or mismatched evidence| Reject[Reject / investigate]
~~~

## Trust boundaries and threat model

| Threat | Required control | Residual limitation |
|---|---|---|
| Artifact replaced after scanning | Bind all evidence to immutable image digest | Digest alone does not identify a trusted builder |
| SBOM altered or stale | Hash SBOM, bind it to image digest, regenerate on rebuild | Hash proves file integrity only relative to trusted hash source |
| Unauthorized signer | Verify certificate/key identity and issuer against explicit policy | A trusted identity can still sign vulnerable content |
| Compromised build workflow | Provenance, protected source/workflow, least-privilege runner | Provenance is only as trustworthy as builder and workflow |
| Missing or incomplete inventory | Require expected SBOM formats and non-empty inventory; document scope | Scanner inventory may omit runtime downloads or inaccessible components |
| Replay of old evidence | Require artifact digest, source revision and build identity to match current release | Policy must define freshness and revocation handling |
| Secret leakage in metadata | Scan/redact metadata and never embed credentials in annotations | SBOMs and attestations may expose internal names and versions |

## Core concepts — do not conflate

- **Digest:** identifies exact bytes. It does not prove origin or safety.
- **SBOM:** describes inventoried components and relationships. It does not prove absence of vulnerabilities or completeness.
- **Signature:** binds a signing identity/key to a digest or payload under a trust model. It does not prove the artifact is benign.
- **Attestation:** signed statement about a subject and predicate (for example, build provenance).
- **Provenance:** records how an artifact was produced, including source and builder context. Its value depends on trust in the builder and controls.
- **Policy decision:** evaluates all required evidence and context; no single scanner or cryptographic primitive is sufficient.

## Labs

- [L04-04 — Kubernetes Promotion Admission and Least-Privilege Enforcement](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L04-04-kubernetes-promotion-admission): CRD, CEL admission, fencing annotations, RBAC split and direct-writer denial.

1. [L04-01 — SBOM generation, validation and comparison](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L04-01-sbom-engineering)
2. [L04-02 — Cosign artifact signing and verification](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L04-02-cosign-signing)
3. [L04-03 — Provenance and attestation verification](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L04-03-provenance-attestations)

## Advanced Engineering Reference / Module 05 Prerequisite

The [VEX Trust and Release Promotion Engineering Reference](vex-trust-and-release-promotion.md) is an **optional advanced engineering reference**, not a mandatory Module 04 learner lab. It covers authenticated VEX approvals, Kubernetes admission and fencing, PostgreSQL promotion coordination, anti-replay, revocation and separation of duties. Complete the Module 04 core labs first; this material is an engineering prerequisite for the advanced Module 05 SecureBank capstone. The full reference is intentionally kept outside the core Module 04 sequence.

## CI cryptographic reference profile

The Academy workflow now builds and exports the SecureBank image archive, generates CycloneDX and SPDX SBOMs from that archive, signs the exact archive bytes with keyless Cosign 3.1.6, and verifies the certificate identity against the exact repository/workflow/ref and GitHub OIDC issuer. A tamper-positive negative test must be rejected.

The workflow also generates a GitHub SLSA provenance attestation for the same archive using a pinned `actions/attest` commit. `gh attestation verify` is constrained to the repository, workflow and source ref. The evidence parser then checks the SLSA v1 subject digest, source repository/commit and workflow path/ref before the normalized result is passed to the release policy.

The signing job uses `contents: read`, `id-token: write` and `attestations: write`; it does not push images to a public registry. The signed object is the exported container archive, not an OCI registry manifest. This is a real cryptographic CI exercise, but does not certify registry signature workflows or enterprise key management.

## SBOM vulnerability and license risk policy

Module 04 also includes `scripts/module-04/sbom_risk_gate.py`, a deterministic policy evaluator that consumes a CycloneDX inventory, Trivy vulnerability JSON and an explicit policy file. It blocks HIGH/CRITICAL findings, always rejects UNKNOWN or missing severity, and can reject configured license identifiers. Components without license metadata are handled by an explicit `unknown_license_action` (`reject`, `warn`, or `allow`); the example uses `warn` because SBOM license metadata is often incomplete and must not be silently treated as a legal conclusion.

~~~bash
trivy image --scanners vuln --format json --output reports/trivy-vulnerabilities.json securebank-api:hardened-ci
python scripts/module-04/sbom_risk_gate.py \
  --cyclonedx reports/securebank.cdx.json \
  --vulnerabilities reports/trivy-vulnerabilities.json \
  --policy policy/sbom-risk-policy.example.json \
  --output reports/sbom-risk-decision.json
~~~

The baseline example denies AGPL-3.0-only, GPL-3.0-only and SSPL-1.0 identifiers. These are training defaults, not universal legal rules: organizations must define their own compatibility and exception policy with legal/compliance input. The evaluator compares exact identifiers/expressions; it does not parse SPDX expressions into a full license logic model. It does not implement VEX, exploitability, reachability or exception expiry. A PASS means only that the supplied report and configured checks passed; it does not prove SBOM completeness, scanner coverage, absence of vulnerabilities, or legal compliance.

CI runs deterministic positive and negative fixtures rather than asserting a fixed vulnerability count from a live database. Scanner findings vary with the Trivy database snapshot.


### Governed VEX decisions — exact scope only

The legacy SBOM risk-gate helper supports a deliberately narrow OpenVEX-shaped governance envelope for compatibility tests only. It is unsigned and must not be used for production suppression. The production CLI rejects `--vex-bundle` and `--vex-policy`. A `not_affected` statement can suppress a production finding only through the authenticated approval path when all of the following match exactly:

- vulnerability identifier;
- package URL (PURL) extracted from the Trivy finding;
- immutable artifact SHA-256 digest in both the VEX envelope and approval;
- an accepted `not_affected` justification and non-empty impact statement;
- a non-expired, Cosign-verified approval with distinct authenticated requester and approver, authorized role, ticket reference, rationale and compensating control.

The evaluator never suppresses `affected`, `fixed` or `under_investigation` statements. Missing PURL, missing approval, expired approval or digest mismatch leaves the finding blocking. Wildcards are prohibited. VEX does not change scanner severity or claim that a vulnerability has been fixed.

Production invocation (all signed approval inputs are mandatory together):

~~~bash
python scripts/module-04/sbom_risk_gate.py \
  --cyclonedx reports/securebank.cdx.json \
  --vulnerabilities reports/trivy-vulnerabilities.json \
  --policy policy/sbom-risk-policy.example.json \
  --vex-document reports/openvex.json \
  --vex-approval-payload reports/vex-approval.json \
  --vex-signature-bundle reports/vex-approval.sigstore.json \
  --vex-trust-policy policy/vex-trust-policy.example.json \
  --artifact-digest sha256:<64-lowercase-hex> \
  --output reports/sbom-risk-decision.json
~~~

The sample files are in `policy/openvex-governance.example.json`, `policy/vex-policy.example.json` and `schemas/openvex-governance.schema.json`. The production path invokes the VEX signature verifier, which constrains the exact Cosign signer identity and OIDC issuer and binds the signed approval payload to the canonicalized VEX document, exact artifact digest, vulnerability and PURL. The supported OpenVEX profile remains a subset, not a full official OpenVEX schema validator. The legacy governance envelope is compatibility-only and is rejected by the production CLI. The example context and identifiers are synthetic; replace them with organization-owned VEX statements and approvals. Never treat a manually edited JSON approval as an authenticated approval record.

## Executable promotion policy

The repository includes strict JSON contracts in `schemas/release-evidence.schema.json` and `schemas/release-policy.schema.json`, plus `scripts/module-04/release_policy.py`. The evaluator consumes an evidence bundle and release policy and fails closed on missing or mismatched evidence:

~~~bash
python scripts/module-04/release_policy.py --evidence reports/release-evidence.json --policy policy/release-policy.json
~~~

The evidence contract binds the artifact digest, source repository/revision, CycloneDX and SPDX hashes, signature subject, signer identity and issuer, provenance subject, source revision, builder identity and issuer. The gate rejects any absent, malformed or mismatched field.

**Important trust boundary:** this policy evaluator does not perform cryptographic verification. The `verified` fields must be populated only by successful, identity-constrained Cosign and attestation verifier steps. Never accept a learner-edited JSON boolean as cryptographic proof. CI integration must connect verifier exit status and parsed output to this evidence contract.

## Promotion policy — baseline

Promotion requires all of the following:
- SBOMs refer to the exact image digest being promoted.
- CycloneDX and SPDX documents pass structural and inventory checks.
- SBOM SHA-256 manifest validates.
- Signature verifies under an explicitly configured signer identity/key trust policy.
- Provenance subject digest matches the artifact digest.
- Source revision, repository and builder identity satisfy release policy.
- Required evidence is present, current and retained.

Missing, malformed, mismatched or unverifiable evidence is **REJECTED**, not silently downgraded to a warning.

### Keyless transparency-log privacy

The keyless Cosign exercise uses Sigstore transparency services. Signing creates a public, append-only transparency-log record that cannot be removed later. Only synthetic training artifacts and non-sensitive metadata may be signed. Never include secrets, personal data, confidential source contents or internal-only identifiers in signed payloads or annotations.

## Safety and lab isolation

- Use only synthetic training images and disposable local keys.
- Never use production signing keys or credentials in the training environment.
- Do not publish private keys, Cosign password files, OIDC tokens or sensitive attestations.
- A locally generated key demonstrates mechanics only; it does not establish enterprise trust.
- Keyless signing requires an explicitly trusted OIDC issuer and identity policy; never accept any signer identity by default.
- Do not push learner images to public registries.

## Acceptance criteria

- [ ] Learner generates CycloneDX and SPDX SBOMs from a known image digest.
- [ ] Structural validation rejects malformed documents and empty package inventories.
- [ ] SHA-256 manifest detects a modified SBOM.
- [ ] Learner explains why digest, SBOM, signature and provenance provide different assurances.
- [x] Cosign verification accepts the correct artifact and rejects tampered content or wrong identity (dedicated cryptographic CI job passed in Run #174).
- [x] Provenance subject digest and source/builder claims are checked against release policy (dedicated cryptographic CI job passed in Run #174).
- [ ] Promotion policy rejects missing or mismatched evidence (8 deterministic release-policy tests plus 6 provenance-parser tests cover positive and negative cases).
- [ ] Keys, temporary credentials, containers and reports are cleaned up.

## Self-paced Knowledge Check — Questions, Answers and Rubric

Attempt the questions before consulting the answer key.

### Questions

1. What assurance does an SBOM provide, and what does it not prove?
2. Explain the difference between an artifact digest, a signature and provenance.
3. What must be checked when verifying a keyless Cosign signature?
4. Under what conditions may a VEX `not_affected` decision influence release policy?
5. Why must the same immutable digest be bound across SBOM, signature, provenance and deployment?
6. What should happen when VEX approval is missing, expired, revoked, replayed or scope-mismatched?

### Answer key

1. An SBOM inventories observed components and relationships. It does not guarantee completeness, safety, license compliance or absence of vulnerabilities.
2. A digest identifies exact bytes. A signature binds a signer identity/key to a payload under a trust policy. Provenance is a signed claim about source, builder and build process. None alone proves an artifact is benign.
3. Verify the exact payload, certificate identity, OIDC issuer, repository/workflow/ref constraints and expected digest. Cryptographic validity under an untrusted identity is insufficient.
4. Only when the decision is exact-scoped to the vulnerability, PURL and artifact digest, authenticated by an authorized independent approver, current, unrevoked and protected against replay. It does not erase scanner findings.
5. Without common digest binding, the release could deploy bytes different from those inventoried, signed or attested.
6. Fail closed: reject or hold promotion, preserve the reason and require a new authorized decision; never silently downgrade or bypass the control.

### Self-assessment rubric

| Criterion | Weight | Full-credit evidence |
|---|---:|---|
| SBOM interpretation | 15% | Explains inventory scope and limitations |
| Digest and integrity | 15% | Distinguishes byte identity from authenticity |
| Signature and identity | 20% | Verifies signer, issuer, subject and policy |
| Provenance | 20% | Checks source, builder, workflow and subject digest |
| VEX governance | 20% | Enforces exact scope, approval, expiry, revocation and anti-replay |
| Promotion/cleanup | 10% | Demonstrates fail-closed decision and evidence cleanup |

Pass: 70% minimum and no critical signer-identity, digest-binding or VEX-approval failure. Repeat the affected lab's negative case and retest after any failure.

## Status and limitations

Module 04 is **BUILDING (CI passed; VM not run)**. Earlier GitHub-hosted runs established selected SBOM, Cosign, provenance, VEX, PostgreSQL and Kubernetes checks on their respective commits. Those historical results do not certify the current integration head or the clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop workstation matrix. The current-head workflows must complete successfully, followed by both clean workstation profiles, instructor review, learner challenge execution, cohort feedback and verified cleanup before READY.


### VEX-T5 — Approval registry and release promotion

The reference registry is implemented in `scripts/module-04/vex_approval_registry.py`. Its `register` command invokes `verify_approval()` before persistence, so the local CLI does not accept a learner-supplied verification boolean as proof:

~~~bash
python scripts/module-04/vex_approval_registry.py register \
  --database reports/vex-approvals.sqlite \
  --payload reports/vex-approval.json \
  --bundle reports/vex-approval.sigstore.json \
  --vex-document reports/openvex.json \
  --trust-policy policy/vex-trust-policy.example.json \
  --artifact-digest sha256:<64-lowercase-hex>

python scripts/module-04/vex_approval_registry.py status \
  --database reports/vex-approvals.sqlite --approval-id <approval-id>

python scripts/module-04/vex_approval_registry.py revoke \
  --database reports/vex-approvals.sqlite --approval-id <approval-id> \
  --actor-subject user:security-admin --reason "risk reassessment" \
  --revocation-ref SEC-REV-123

python scripts/module-04/vex_approval_registry.py verify-audit \
  --database reports/vex-approvals.sqlite
~~~

The SQLite reference stores immutable approval rows and append-only registration/revocation events. Events are chained by SHA-256 and the verifier checks the chain. Duplicate approval IDs are rejected as replay; revocation is one-way. The local registry is a training/reference component, not a distributed or independently tamper-proof ledger. A privileged database operator can replace the database or truncate its tail; production must externally anchor chain heads, replicate to protected/WORM storage, enforce database access controls and provide authenticated revocation APIs. The CLI actor string is not human authentication: production revocation must be authorized by an authenticated control plane.

The release promotion engine is `scripts/module-04/release_promotion.py`. It evaluates the exact approval ID, artifact digest, CVE and PURL against the registry and emits four explicit states:

| State | Meaning |
|---|---|
| `PASS` | Base evidence is valid and every required VEX exception is active and exact-scope |
| `REJECT` | Base evidence failed, malformed scope or digest/scope mismatch |
| `HOLD` | Required evidence/approval is missing, expired or cannot be established |
| `REVOKE` | At least one approval has been revoked; promotion is denied |

The promotion engine never rebuilds the artifact. The release orchestrator must promote the already verified digest. An unavailable/corrupt registry audit chain yields `HOLD`, not permission to continue. These scripts are reference policy components; the local SQLite deployment does not yet provide high availability, authenticated user sessions, ticketing integration or external identity lifecycle.
