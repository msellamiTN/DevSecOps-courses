# Instructor Guide — Module 04 Software Supply Chain Security

## Delivery intent

Learners must distinguish inventory, integrity, identity and provenance. Do not teach cryptographic signing as a blanket “secure artifact” stamp.

## Before class

- Confirm the exact Trivy and Cosign versions and verify their installation provenance.
- Prepare a synthetic hardened image and record its immutable digest.
- Generate reference CycloneDX and SPDX SBOMs.
- Prepare a tampered SBOM, tampered image and mismatched provenance examples.
- Verify the training registry is private/local and that learner cleanup is possible.
- For keyless exercises, constrain the expected OIDC issuer and certificate identity to the exact training repository/workflow.

## Facilitation sequence

1. Draw the supply-chain trust graph: source, dependencies, builder, artifact, SBOM, signer, attestation, verifier and promotion.
2. Ask learners what a digest proves, then identify what it cannot prove.
3. Compare CycloneDX and SPDX inventories and discuss scope, dependency relationships and blind spots.
4. Demonstrate SBOM tampering and distinguish a hash manifest from an authenticated signature.
5. Sign an immutable image and verify both positive and negative cases.
6. Inspect provenance subject, source revision, builder identity and materials.
7. Apply the promotion policy and require a defensible accept/reject decision.

## Critical failure conditions

- Private signing key or token is committed, logged or shared.
- Learner accepts a signature without checking signer identity under policy.
- Learner promotes a different digest from the one covered by the SBOM/signature/attestation.
- Missing or malformed evidence is treated as a warning and bypassed.
- Learner claims an SBOM proves absence of vulnerabilities or complete runtime inventory.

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

BUILDING. CI integration, exact toolchain pinning, local registry behavior and learner workstation compatibility must be validated before cohort delivery.
