# Instructor Guide — Module 04 Software Supply Chain Security

## Delivery intent

Learners must distinguish inventory, integrity, identity and provenance. Do not teach cryptographic signing as a blanket “secure artifact” stamp.

## Before class

- Confirm the exact Trivy and Cosign versions and verify their installation provenance.
- Prepare a synthetic hardened image and record its immutable digest.
- Generate reference CycloneDX and SPDX SBOMs.
- Prepare a tampered SBOM, tampered image and mismatched provenance examples.
- Verify the training registry is private/local and that learner cleanup is possible.
- For keyless exercises, constrain the expected OIDC issuer and certificate identity to the exact training repository/workflow/ref.
- Review the Academy cryptographic job: checksum-pinned Cosign and GitHub CLI, image-archive export, SBOM generation, keyless signature verification, tamper rejection, GitHub SLSA provenance, and release-policy evaluation.
- Confirm the signing job has only `contents: read`, `id-token: write` and `attestations: write`; do not add package publishing permissions for the archive exercise.
- Explain that keyless Sigstore signing writes to a public, append-only transparency log; entries are immutable. Use only synthetic artifacts and non-sensitive metadata.

## Facilitation sequence

1. Draw the supply-chain trust graph: source, dependencies, builder, artifact, SBOM, signer, attestation, verifier and promotion.
2. Ask learners what a digest proves, then identify what it cannot prove.
3. Compare CycloneDX and SPDX inventories and discuss scope, dependency relationships and blind spots.
4. Demonstrate SBOM tampering and distinguish a hash manifest from an authenticated signature.
5. Generate a Trivy vulnerability report and run the SBOM risk gate. Ask learners to explain HIGH/CRITICAL rejection, UNKNOWN severity handling, denied license identifiers and unknown-license metadata policy.
6. Run synthetic Break/Fix cases: inject HIGH and UNKNOWN vulnerabilities, add a denied license, then compare unknown-license warn versus reject behavior.
7. Inspect the OpenVEX-shaped not_affected statement and its separate digest-bound approval record. Verify exact vulnerability/PURL/digest binding, expiry, distinct owner/reviewer and ticket reference. Demonstrate that affected/under_investigation or missing PURL never suppresses a finding.
7. Sign the exported image archive with keyless Cosign and verify exact identity/issuer; verify tamper rejection. Clarify that this is blob signing, not an OCI registry signature.
8. Generate and inspect the GitHub SLSA v1 provenance attestation; verify subject digest, source commit, repository, ref and workflow identity.
9. Apply the promotion policy and require a defensible accept/reject decision.

## Critical failure conditions

- Private signing key or token is committed, logged or shared.
- Confidential metadata, personal data or secrets are included in a payload or annotation sent to a public transparency log.
- Learner accepts a signature without checking signer identity under policy.
- Learner promotes a different digest from the one covered by the SBOM/signature/attestation.
- Missing or malformed evidence is treated as a warning and bypassed.
- Learner claims an SBOM proves absence of vulnerabilities or complete runtime inventory.
- Learner interprets the example license deny-list as legal advice or treats missing license metadata as proof of compatibility.
- Learner treats a VEX statement as a vulnerability fix, accepts an expired or mismatched approval, or bypasses the independent-review requirement.

## Assessment rubric

| Dimension | Weight |
|---|---:|
| Supply-chain threat model and trust boundaries | 15% |
| SBOM generation, comparison and limitations | 20% |
| Digest and integrity verification | 15% |
| Signature verification and signer identity | 20% |
| Provenance and attestation policy | 20% |
| Cleanup and technical defense | 10% |

Pass threshold: 70%, with no critical key-handling or identity-verification failure.

## Status

**BUILDING — GitHub-hosted runtime evidence exists; current consolidated-head revalidation is in progress.** SBOM, Cosign, provenance, VEX, PostgreSQL fencing, Kind admission/RBAC and PostgreSQL-to-Kubernetes effect scenarios have recorded passing GitHub-hosted VM runs. The strict MkDocs build exposed instructor-guide links, now corrected and being rerun. Instructor rehearsal, learner challenge execution and cohort review remain open READY gates. No learner-owned VM or self-hosted runner is required.


## Self-paced knowledge-check answer key and rubric

### Expected answers

1. **SBOM:** CycloneDX/SPDX inventories describe observed components and relationships; neither guarantees completeness, safety or legal compliance.
2. **Digest:** identifies exact bytes, not origin or trust.
3. **Signature:** verifies a payload under a signer identity and issuer policy; it does not prove the artifact is benign.
4. **Provenance:** verifies claims about source, builder and workflow only when the attestation and identity constraints are independently checked.
5. **VEX:** a scoped `not_affected` decision needs exact vulnerability, PURL and artifact digest binding plus a separately authenticated, current approval; it never rewrites the scanner result.
6. **Promotion:** missing, expired, revoked, replayed or mismatched evidence must fail closed. A valid release binds one digest across SBOM, signature, provenance and deployment.

### Scoring rubric

| Criterion | Weight | Full-credit evidence |
|---|---:|---|
| Supply-chain threat model | 15% | Assets, trust boundaries and residual threats |
| SBOM generation and limitations | 20% | Two valid formats, inventory comparison and limitations |
| Digest/integrity reasoning | 15% | Tamper detection and hash-versus-authenticity distinction |
| Signature and identity verification | 20% | Exact payload, signer identity and issuer checks |
| Provenance and promotion | 20% | Source/workflow/subject binding and fail-closed decision |
| Cleanup and defense | 10% | Key/metadata hygiene, cleanup and residual-risk defense |

Pass: 70% minimum and no critical key-handling, identity-verification or evidence-binding failure.
