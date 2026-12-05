# L04-03 — Build Provenance and Attestation Verification

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Inspect a signed provenance attestation and decide whether the subject, source revision, builder identity and workflow satisfy a release policy.

## Concepts

A provenance statement is a claim about how an artifact was produced. Verify the attestation signature and identity, then inspect its predicate. Do not treat the presence of an attestation as proof that the build was trustworthy.

## Step 1 — Obtain a training attestation

Use the instructor-provided training artifact and its provenance bundle, or generate a GitHub artifact attestation in a dedicated training repository using GitHub's documented attestation workflow. The workflow requires narrowly scoped permissions and an OIDC-enabled trusted builder.

Do not use production artifacts or grant broad repository permissions for this exercise.

## Step 2 — Verify the attestation

For GitHub artifact attestations, use a pinned GitHub CLI version and the documented gh attestation verify command. Constrain the expected repository and inspect the verified predicate.

Example shape (replace placeholders with the exact training artifact and repository):

~~~bash
gh attestation verify ./securebank-image.tar \
  --repo OWNER/REPOSITORY \
  --format json
~~~

A successful cryptographic verification is only the first stage. Check that the subject digest equals the artifact digest being promoted, source repository and commit are expected, builder/workflow identity is approved, build parameters and materials are consistent with policy, and evidence is fresh and tied to the intended release.

## Step 3 — Negative tests

The policy must reject:
- a different artifact digest;
- a provenance statement from an unapproved repository/workflow;
- missing source revision or builder identity;
- malformed or unsigned evidence;
- an expired or superseded release record, where freshness policy applies.

## Challenge

Write a concise promotion decision with evidence references and explicit reasons for acceptance or rejection. Distinguish verified claims from assumptions.

## Cleanup

Remove temporary artifact bundles and reports. Retain only sanitized evidence and the exact tool/version record.
