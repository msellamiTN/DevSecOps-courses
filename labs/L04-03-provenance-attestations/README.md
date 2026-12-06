# L04-03 — Build Provenance and Attestation Verification

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Generate and verify a GitHub SLSA provenance attestation for the exact SecureBank image archive, then enforce subject digest, source commit and workflow identity.

## Concepts

A provenance statement is a claim about how an artifact was produced. The CI reference uses GitHub artifact attestations, backed by a short-lived Sigstore signing certificate. Verification must constrain the repository and signer workflow; merely finding an attestation is insufficient.

## CI reference profile

The Academy workflow uses a pinned actions/attest release and narrowly scoped permissions:

~~~yaml
permissions:
  contents: read
  id-token: write
  attestations: write
~~~

The workflow attests the exported image archive:

~~~yaml
- name: Generate build provenance
  uses: actions/attest@<pinned-commit>
  with:
    subject-path: reports/securebank-image.tar
~~~

The verifier checks the artifact against the repository and exact workflow identity:

~~~bash
gh attestation verify reports/securebank-image.tar \
  --repo OWNER/REPOSITORY \
  --signer-workflow OWNER/REPOSITORY/.github/workflows/academy-quality.yml \
  --source-ref "$GITHUB_REF" \
  --format json > reports/provenance-verification.json
~~~

The command must succeed before the evidence parser is invoked. The parser then requires a single SLSA v1 statement whose subject SHA-256 matches the archive, whose resolved source dependency contains the expected repository and commit, and whose workflow repository, ref and path match the expected run.

## Evidence extraction and policy

~~~bash
python scripts/module-04/attestation_evidence.py \
  --report reports/provenance-verification.json \
  --artifact reports/securebank-image.tar \
  --repository "$GITHUB_REPOSITORY" \
  --revision "$GITHUB_SHA" \
  --ref "$GITHUB_REF" \
  --workflow-path ".github/workflows/academy-quality.yml" \
  --output reports/provenance-evidence.json

python scripts/module-04/release_policy.py \
  --evidence reports/release-evidence.json \
  --policy reports/release-policy.json
~~~

The parser does not perform cryptographic verification. It consumes JSON emitted by a successful gh attestation verify command, which is constrained by repository, signer workflow and source ref. The parser independently checks the subject digest, source commit and workflow metadata before producing normalized evidence.

## Negative tests

The policy and parser must reject:
- a different artifact digest;
- a provenance statement from another repository or workflow;
- a source commit mismatch;
- a missing or malformed SLSA v1 predicate;
- a missing or mismatched subject digest;
- missing signature verification or an unapproved signer.

## Challenge

Write a promotion decision with evidence references and explicit reasons for acceptance or rejection. Distinguish verified claims from assumptions.

## Cleanup

Remove temporary artifact bundles and reports. Retain only sanitized evidence and exact tool/version records.
