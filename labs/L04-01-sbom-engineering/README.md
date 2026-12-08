# L04-01 — SBOM Generation, Validation and Risk Evaluation

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · Practitioner · 120 minutes

## 1. Business Scenario
SecureBank needs an inventory of the exact container artifact being released and a repeatable way to evaluate vulnerability and license risk without confusing inventory with assurance.

> **Release project — Phase 4/5 — Supply-chain trust.** Hardest question of the release: prove *what* the artifact contains, bound to its exact bytes. **In:** `reports/securebank-image.tar` (from L02-02). **Out:** CycloneDX + SPDX + `sbom.sha256` + gate decision — a REJECT on the fat base is a *correct* fail-closed result. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Generate CycloneDX and SPDX SBOMs for one immutable image, validate structure and hashes, run the vulnerability/license gate, and exercise the narrowly scoped VEX governance example.

> **You will produce:** `practice/securebank.cdx.json`, `practice/securebank.spdx.json`, `practice/sbom.sha256`, `practice/trivy-vulns.json`, `practice/sbom-risk-decision.json`, `practice/validation-evidence.txt`.

> **Depends on:** L02-02 (`securebank-api:hardened-ci` image). Feeds: these SBOMs are the artifact evidence L04-02 signs, L04-03 attests, and L05-02 binds in the capstone manifest.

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
Docker Engine/Desktop, Trivy 0.76.0 (pinned — see L02-01), Python 3.12+, the Module 04 scripts/policy/schema files, and the hardened SecureBank image `securebank-api:hardened-ci`. If the image does not exist locally, build the reference from L02-02 first (same recipe CI uses):

```bash
docker build -t securebank-api:hardened-ci \
  -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/solution/Dockerfile" \
  "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter"
```

Use synthetic images and metadata only.

## 6. Starter Environment
- `scripts/module-04/sbom_validate.py`
- `scripts/module-04/sbom_risk_gate.py`
- `policy/sbom-risk-policy.example.json`
- `policy/openvex-governance.example.json`
- `schemas/openvex-governance.schema.json`

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant Img as Image/artifact
    participant Sy as Syft
    participant B as sbom.cdx.json
    participant R as Risk decision
    Img->>Sy: inventory packages
    Sy-->>B: components + versions + licenses
    B->>R: per-component accept/flag
    R-->>Dev: supply-chain visibility evidence
```
An SBOM is an inventory, not a vulnerability verdict, signature or completeness guarantee. CycloneDX and SPDX may model relationships and metadata differently. Scanner output depends on tool version, database freshness and image visibility.

> **Deck variant (labs 04.1–04.2):** the deck uses **Syft** to generate (`syft $IMG -o cyclonedx-json > sbom.cdx.json`) and **Grype** to scan the SBOM (`grype sbom:sbom.cdx.json`) — the key property is that scanning the SBOM detects newly-disclosed CVEs *without rebuilding the image*. This lab uses Trivy for both; the Syft+Grype pair is an equivalent toolchain. Whatever tool you use, the artifact binding (`sbom.sha256`) is the control.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize `practice/` and generate CycloneDX + SPDX SBOMs

- **Working directory:** repository root
- **Target files:** `labs/L04-01-sbom-engineering/practice/securebank.cdx.json`, `securebank.spdx.json`, `sbom.sha256` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L04-01 2>/dev/null || git switch practice/L04-01   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice"
docker image inspect securebank-api:hardened-ci --format '{{.Id}}'
trivy image --format cyclonedx --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" securebank-api:hardened-ci
trivy image --format spdx-json --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" securebank-api:hardened-ci
(cd "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice" && sha256sum securebank.cdx.json securebank.spdx.json > sbom.sha256)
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


### Task 2 — Validate SBOM structure and evaluate vulnerability/license risk

- **Target file:** `labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json` (create)

```bash
python3 scripts/module-04/sbom_validate.py \
  --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"

trivy image --scanners vuln --format json --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/trivy-vulns.json" securebank-api:hardened-ci

python3 scripts/module-04/sbom_risk_gate.py \
  --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
  --vulnerabilities "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/trivy-vulns.json" \
  --policy policy/sbom-risk-policy.example.json \
  --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json" || true
```

<details>
<summary>Hint — `sbom_risk_gate.py` REJECTs on a clean build</summary>

A fresh Debian base legitimately carries HIGH CVEs plus GPL-3.0 license flags — REJECT is the *correct* fail-closed outcome, not a bug in your SBOM. The grader only requires the decision file to exist and record the evaluation.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why must the CycloneDX and SPDX documents describe the *same immutable digest*, not just the same tag?
2. The risk gate returned `REJECT` on a clean build — what policy inputs drive that outcome besides CVEs?

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — sbom_validate.py passes on CycloneDX, SPDX, and SHA-256 sidecar
[PASS] Task 2 — sbom-risk-decision.json records policy evaluation
LAB SCORE: 2/2 PASS
```

Record image ID/digest, Trivy version/database timestamp, SBOM document identity, package/component counts, hashes and validator result. HIGH/CRITICAL and UNKNOWN/missing severity reject; configured denied licenses reject; unknown license metadata follows the explicit example policy.

## 10. BREAK — Controlled Failure

**Break A — stale hash sidecar.** Modify one SBOM record without regenerating `sbom.sha256`:

**Step 1 — Tamper a copy of the CycloneDX report:**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" /tmp/cdx-tampered.json
python3 - <<'PYEOF'
import json
d=json.load(open("/tmp/cdx-tampered.json"))
d["components"][0]["name"]="tampered-name"
json.dump(d,open("/tmp/cdx-tampered.json","w"))
PYEOF
```

**Step 2 — Re-run the validator — the hash binding must break:**

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/sbom_validate.py --cyclonedx /tmp/cdx-tampered.json \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"; echo "exit=$?"
```

Expected: `FAIL` — hash mismatch proves the sidecar is bound to exact bytes.

**Break B — policy rejection.** Inject a synthetic HIGH finding or denied license into a copy of `trivy-vulns.json` and rerun `sbom_risk_gate.py` — the gate must still `REJECT`. Do not edit the real scanner output and present it as authentic.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Regenerate the SBOM from the exact image:**

```bash
trivy image --format cyclonedx --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" securebank-api:hardened-ci
```

**Step 2 — Regenerate the hash sidecar over both SBOMs:**

```bash
(cd "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice" && sha256sum securebank.cdx.json securebank.spdx.json > sbom.sha256)
```

**Step 3 — Re-run validation:**

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/sbom_validate.py --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"
```

Expected: `PASS`.

For vulnerability findings, update/rebuild the artifact or document a policy-approved exception; never edit scanner output to pretend a vulnerability was fixed.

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

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 2/2 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L04-01/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done
Both inventories describe the same immutable image, integrity and policy checks behave correctly, VEX scope is exact, the learner explains limitations and cleanup is verified.
