# L04-01 — SBOM Generation, Validation and Risk Evaluation

> **Status:** BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) · Practitioner · 120 minutes

## 1. Business Scenario
SecureBank needs an inventory of the exact container artifact being released and a repeatable way to evaluate vulnerability and license risk without confusing inventory with assurance.

## 2. Mission
Generate CycloneDX and SPDX SBOMs for one immutable image, validate structure and hashes, run the vulnerability/license gate, and exercise the narrowly scoped VEX governance example.

## 3. Learning Objectives
- Explain SBOM purpose, scope and limitations.
- Generate CycloneDX and SPDX for the same artifact.
- Bind inventories to an immutable image identity and verify sidecar hashes.
- Apply vulnerability/license policy and understand exact VEX scope.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Image[Immutable SecureBank image digest] --> Trivy[Trivy SBOM generator]
  Trivy --> C[ CycloneDX ]
  Trivy --> S[ SPDX ]
  C --> Hash[SHA-256 sidecar + validator]
  S --> Hash
  Image --> Vuln[Trivy vulnerability scan]
  Vuln --> Gate[Vulnerability/license risk gate]
  Hash --> Gate
  VEX[Scoped VEX + separate approval] --> Gate
  Gate -->|pass / block| Decision[Release decision]
```
The image, scanner database, SBOM files and VEX approval are separate trust inputs. A locally generated hash sidecar is not an authenticated signature.

## 5. Prerequisites
Docker Engine/Desktop, Trivy 0.77.0, Python 3.12+, hardened SecureBank image `securebank-api:hardened-ci`, and the Module 04 scripts/policy/schema files. Use synthetic images and metadata only.

## 6. Starter Environment
- `scripts/module-04/sbom_validate.py`
- `scripts/module-04/sbom_risk_gate.py`
- `policy/sbom-risk-policy.example.json`
- `policy/openvex-governance.example.json`
- `schemas/openvex-governance.schema.json`

## 7. LEARN — Context
An SBOM is an inventory, not a vulnerability verdict, signature or completeness guarantee. CycloneDX and SPDX may model relationships and metadata differently. Scanner output depends on tool version, database freshness and image visibility.

## 8. BUILD — Implementation
Inspect image identity and generate both formats:
```bash
docker image inspect securebank-api:hardened-ci --format '{{.Id}}'
mkdir -p reports
trivy image --format cyclonedx --output reports/securebank.cdx.json securebank-api:hardened-ci
trivy image --format spdx-json --output reports/securebank.spdx.json securebank-api:hardened-ci
(cd reports && sha256sum securebank.cdx.json securebank.spdx.json > sbom.sha256)
```
Validate:
```bash
python scripts/module-04/sbom_validate.py --cyclonedx reports/securebank.cdx.json --spdx reports/securebank.spdx.json --hashes reports/sbom.sha256
```

## 9. VALIDATE — Evidence
Record image ID/digest, Trivy version/database timestamp, SBOM document identity, package/component counts, hashes and validator result. Run Trivy vulnerability scan and `sbom_risk_gate.py` using the example policy. HIGH/CRITICAL and UNKNOWN/missing severity reject; configured denied licenses reject; unknown license metadata follows the explicit example policy.

## 10. BREAK — Controlled Failure
Modify one SBOM package record without updating its hash manifest; validation must fail. Separately inject a synthetic HIGH/UNKNOWN finding or denied license into a test fixture; the risk gate must reject it.

## 11. FIX — Diagnosis and Remediation
Regenerate the SBOM from the exact image, regenerate hashes and rerun validation. For vulnerability findings, update/rebuild the artifact or document a policy-approved exception; never edit scanner output to pretend a vulnerability was fixed.

## 12. EXPLAIN — Engineering Reasoning
Explain the difference between hash consistency and authenticity, inventory and completeness, vulnerability detection and exploitability, and policy warning versus rejection. Explain why the example license list is not legal advice.

## 13. CHALLENGE — Independent Engineering
Compare CycloneDX and SPDX inventories. Produce an artifact record with immutable digest, tool/database versions, formats, component counts, hashes, risk decision and known omissions. Extend a positive/negative policy test without weakening fail-closed behavior.

## 14. SOLUTION — Reference Implementation
The validator and risk gate under `scripts/module-04/` are the reference. The example policy and VEX bundle are synthetic teaching artifacts. The VEX code supports a constrained OpenVEX-shaped subset, not full official schema or cryptographic approval verification.

## 15. CLEANUP
Remove temporary image tags and reports after retaining sanitized evidence. Never commit sensitive SBOM metadata or credentials.

## 16. Evidence Checklist
- [ ] Exact commit, image digest, OS/build and tool/database versions recorded.
- [ ] CycloneDX and SPDX generated from the same artifact.
- [ ] Structure/inventory and SHA-256 checks passed.
- [ ] Vulnerability/license positive and negative policy cases captured.
- [ ] VEX exact vulnerability/PURL/digest scope and approval expiry tested.
- [ ] Evidence sanitized, hashed and cleanup verified.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| Image not found | Docker inspect output | Wrong tag or build not loaded | Build/load the expected image; record its immutable ID |
| Empty SBOM | Trivy log and component count | Unsupported target or wrong image | Verify image and scanner support |
| Hash validation fails | SHA256SUMS and file hash | File changed after manifest generation | Regenerate from artifact and hash again |
| VEX does not suppress | Gate decision details | PURL/digest/ID mismatch or expired approval | Correct exact scope; never broaden with wildcards |
| Risk gate rejects UNKNOWN | Vulnerability JSON | Missing severity is fail-closed | Investigate metadata; do not downgrade automatically |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Execute image build/load, both SBOM generators, structural/hash checks, vulnerability/license positive and negative tests, VEX expiry/scope cases and cleanup on both snapshots. Capture OS/build, Docker/Trivy/database versions, image digest and SHA-256 evidence. CI evidence is separate.

## Definition of Done
Both inventories describe the same immutable image, integrity and policy checks behave correctly, VEX scope is exact, the learner explains limitations and cleanup is verified.
