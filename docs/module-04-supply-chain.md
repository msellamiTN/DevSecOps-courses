# Module 04 — Software Supply Chain Security

> **Status:** SCAFFOLD · **Target duration:** 6 hours · **Level:** Practitioner / Advanced

## Mission
Make software components and build artifacts inspectable, traceable and verifiable from dependency resolution through delivery.

## Competencies
Learners can generate and inspect SBOMs, distinguish CycloneDX and SPDX use cases, identify component provenance, sign an artifact, verify its digest/signature and interpret build provenance.

## Lesson sequence
1. Software supply chain threat landscape and trust assumptions.
2. SBOM purpose, scope, completeness and lifecycle.
3. CycloneDX and SPDX formats; component identity and dependency relationships.
4. SBOM generation, validation, storage and change comparison.
5. Artifact digests, signing identities, keyless signing concepts and Cosign.
6. Attestations, provenance, SLSA levels and in-toto concepts.
7. Verification policy and release promotion.

## Labs
- L04-01 — Generate and inspect CycloneDX and SPDX SBOMs.
- L04-02 — Sign and verify a container artifact.
- L04-03 — Inspect provenance and attestations.

## Evidence
SBOM files, schema/format validation, artifact digest, signature verification output and provenance/attestation evidence.

## Exit criteria
Learner can explain what an SBOM, signature and provenance statement establish—and what each does not establish.

## Important limitation
An SBOM is an inventory, not a vulnerability verdict. A valid signature proves integrity and signer identity under the selected trust model, not that the artifact is safe.