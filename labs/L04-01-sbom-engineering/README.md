# L04-01 — SBOM Generation, Validation and Comparison

**Status: BUILDING** · Suggested duration: 120 minutes.

## Objective

Generate CycloneDX and SPDX inventories for one immutable training image, validate their structure, bind them to the image digest, and detect tampering.

## Preconditions

- Docker Engine/Desktop and Trivy 0.77.0 are installed.
- Use the hardened SecureBank image produced by the preceding labs, or build it from the reviewed solution.
- Work in a disposable directory. Never include credentials or production metadata.

## Step 1 — Identify the exact image

~~~bash
docker image inspect securebank-api:hardened-ci --format '{{index .RepoDigests 0}}'
docker image inspect securebank-api:hardened-ci --format '{{.Id}}'
~~~

Record the image ID/digest and tag separately. A mutable tag is not a release identity.

## Step 2 — Generate both SBOM formats

~~~bash
mkdir -p reports
trivy image --format cyclonedx --output reports/securebank.cdx.json securebank-api:hardened-ci
trivy image --format spdx-json --output reports/securebank.spdx.json securebank-api:hardened-ci
(cd reports && sha256sum securebank.cdx.json securebank.spdx.json > sbom.sha256)
~~~

Inspect package names, versions, dependency relationships where available, metadata and creation timestamps. Explain any components that are absent or represented differently between formats.

## Step 3 — Validate

~~~bash
python scripts/module-04/sbom_validate.py \
  --cyclonedx reports/securebank.cdx.json \
  --spdx reports/securebank.spdx.json \
  --hashes reports/sbom.sha256
~~~

The validator performs structural sanity checks and verifies the SHA-256 sidecar. It is not a substitute for full official CycloneDX/SPDX schema validation or a completeness guarantee.

## Step 4 — Break/Fix

1. Copy one SBOM and alter a package version or name.
2. Run validation using the original hash manifest; it must fail.
3. Regenerate the manifest for the modified file. Explain why this only proves consistency with a newly generated hash, not authenticity.
4. Regenerate the SBOM from the image and compare the package inventory.

## Challenge

Create a release inventory record containing the immutable image digest, tool/version, SBOM formats and hashes, package count per format, generation timestamp and known inventory limitations.

## Cleanup

Remove temporary image tags and reports after preserving sanitized evidence. Do not commit generated SBOMs containing internal metadata unless approved.

## Step 5 — Evaluate vulnerability and license risk

Generate a Trivy vulnerability report for the same image and run the policy gate:

~~~bash
trivy image --scanners vuln --format json \
  --output reports/trivy-vulnerabilities.json securebank-api:hardened-ci

python scripts/module-04/sbom_risk_gate.py \
  --cyclonedx reports/securebank.cdx.json \
  --vulnerabilities reports/trivy-vulnerabilities.json \
  --policy policy/sbom-risk-policy.example.json \
  --output reports/sbom-risk-decision.json
~~~

The example rejects HIGH/CRITICAL vulnerabilities, rejects UNKNOWN severity, and denies the configured license identifiers. Components without license metadata are reported; the example policy warns rather than rejecting them. Change this deliberately to `reject` and observe the impact. Do not interpret the example deny-list as legal advice or a universal compatibility rule.

## Step 6 — Break/Fix and policy challenge

1. Add a synthetic HIGH vulnerability to a copy of the Trivy JSON report; the gate must return exit code 1.
2. Change its severity to UNKNOWN; the gate must still reject it.
3. Add a configured denied license to a CycloneDX component; the gate must reject it.
4. Remove license metadata and compare `warn` versus `reject` policy behavior.
5. Explain why a clean policy result is not proof of SBOM completeness or legal compliance.

Preserve sanitized decision JSON as evidence. Do not edit a real scanner report to claim a finding was fixed; use the synthetic fixture only for policy behavior.
