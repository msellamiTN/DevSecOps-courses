# L04-03 — Build Provenance and Attestation Verification

> **Status:** BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank needs evidence of how a release artifact was built, which source revision produced it and which workflow/builder made the claim.

## 2. Mission
Generate and independently verify a GitHub SLSA provenance attestation for the exact exported artifact, then enforce subject digest, source revision and workflow identity.

## 3. Learning Objectives
- Explain provenance subject, predicate, builder and source dependencies.
- Generate an attestation with least-privilege workflow permissions.
- Verify repository, signer workflow and source ref.
- Validate subject digest and source revision before release-policy evaluation.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Source[Protected source revision] --> Build[Trusted build workflow]
  Build --> Artifact[Exported image archive]
  Build --> Attest[Attestation generation]
  Artifact --> Attest
  Attest --> Store[Attestation service]
  Artifact --> Verify[Independent verifier]
  Store --> Verify
  Policy[Expected repo/ref/workflow/digest] --> Verify
  Verify --> Decision[Release evidence decision]
```
The build workflow is a trust boundary. Provenance is only as trustworthy as the builder identity, workflow protections and verification policy.

## 5. Prerequisites
GitHub CLI with attestation support, GitHub Actions OIDC/attestation permissions, exported `reports/securebank-image.tar`, expected repository/ref/commit and the Module 04 evidence parser.

## 6. Starter Environment
- `scripts/module-04/attestation_evidence.py`
- `scripts/module-04/release_policy.py`
- CI reference workflow: `.github/workflows/academy-quality.yml`
- The subject is the exported image archive; do not relabel it as an OCI registry manifest.

## 7. LEARN — Context
An attestation is a signed statement about a subject and predicate. Provenance describes build origin/process. Finding an attestation is not enough: verify signer workflow, repository, source ref, subject digest and builder identity.

## 8. BUILD — Implementation
The CI job requires narrowly scoped permissions:
```yaml
permissions:
  contents: read
  id-token: write
  attestations: write
```
The workflow attests the exact archive with a pinned `actions/attest` commit. Verify:
```bash
gh attestation verify reports/securebank-image.tar --repo OWNER/REPOSITORY --signer-workflow OWNER/REPOSITORY/.github/workflows/academy-quality.yml --source-ref "$GITHUB_REF" --format json > reports/provenance-verification.json
```
Then parse the verifier output:
```bash
python scripts/module-04/attestation_evidence.py --report reports/provenance-verification.json --artifact reports/securebank-image.tar --repository "$GITHUB_REPOSITORY" --revision "$GITHUB_SHA" --ref "$GITHUB_REF" --workflow-path ".github/workflows/academy-quality.yml" --output reports/provenance-evidence.json
```
The parser does not perform cryptographic verification; it consumes output from the successful constrained verifier.

## 9. VALIDATE — Evidence
Require one expected SLSA v1 statement, matching subject SHA-256, source repository/commit, workflow repository/ref/path and builder identity. Preserve verifier output, parser output, artifact hash, tool versions and exact commit.

## 10. BREAK — Controlled Failure
Use a synthetic negative report with a different subject digest, source commit, repository or workflow path. Each mismatch must be rejected by the parser/policy. Do not edit signed attestations and present them as authentic.

## 11. FIX — Diagnosis and Remediation
Identify which claim is mismatched, rebuild from the intended protected source revision, regenerate provenance through the trusted workflow and rerun constrained verification. Re-evaluate the full evidence bundle after any artifact change.

## 12. EXPLAIN — Engineering Reasoning
Explain why provenance is a claim rather than proof of a safe build, why builder identity matters, why the parser is not a cryptographic verifier, and why evidence must bind to one immutable artifact digest.

## 13. CHALLENGE — Independent Engineering
Write a promotion decision using evidence references. Reject a provenance statement from another repository/workflow/ref and document verified claims separately from assumptions.

## 14. SOLUTION — Reference Implementation
The Academy workflow's pinned attestation action and `gh attestation verify` invocation are the reference. The parser independently validates the expected fields only after verifier success; never feed arbitrary unverified JSON to a policy decision.

## 15. CLEANUP
Remove temporary archives and reports after retaining sanitized evidence. Do not retain credentials, tokens or private keys in the evidence pack.

## 16. Evidence Checklist
- [ ] Artifact digest and source commit recorded.
- [ ] Workflow permissions and pinned action revision recorded.
- [ ] Constrained cryptographic verification succeeded.
- [ ] Subject digest, source repository/ref/commit and workflow path matched.
- [ ] Negative mismatch cases rejected.
- [ ] Parser limitation explained.
- [ ] Evidence sanitized, hashed and temporary files cleaned up.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| No attestation found | gh output and workflow run | Attestation step failed or subject path differs | Confirm exact artifact path and job result |
| Verification rejects signer | Signer workflow identity | Workflow/repository/ref mismatch | Align expected identity with trusted release policy |
| Subject digest mismatch | Archive hash and statement | Artifact changed after attestation | Rebuild and attest the exact final artifact |
| Parser rejects predicate | JSON path/schema details | Wrong predicate version or malformed report | Inspect verifier output; do not bypass required fields |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Run the local artifact/hash and negative parser cases on both snapshots; keyless GitHub attestation remains a CI workflow operation. Record OS/build, exact commit, CLI versions, subject digest, verification constraints, negative tests, cleanup and hashed evidence. Do not infer WSL2 validation from Windows runner status.

## Definition of Done
The provenance claim is cryptographically verified under exact identity constraints, all required subject/source/workflow fields match, negative cases fail closed and cleanup is verified.
