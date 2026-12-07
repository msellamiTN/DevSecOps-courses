# L03-02 — Dependency Inventory and Software Composition Analysis

> **Status:** BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank must understand which third-party packages are shipped, which advisories apply, and whether a safe update is available before releasing the transaction API.

## 2. Mission
Produce a reproducible dependency assessment, triage advisories in context, remediate a vulnerable dependency and preserve evidence of the retest.

## 3. Learning Objectives
- Distinguish direct/transitive dependencies and installed/shipped components.
- Run pip-audit against intentionally vulnerable and patched fixtures.
- Assess affected versions, reachability, exploitability and fixed versions.
- Generate an SBOM and explain inventory limitations.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Manifest[Dependency manifest] --> Resolver[Isolated resolver / venv]
  Resolver --> Inventory[Resolved dependency inventory]
  Inventory --> Audit[pip-audit + advisory source]
  Inventory --> SBOM[CycloneDX / SPDX generator]
  Audit --> Triage[Engineering triage]
  SBOM --> Triage
  Triage --> Gate[Release policy]
  Gate -->|block| Update[Update / exception review]
  Update --> Resolver
```
Dependency manifests and packages are external inputs. Advisory services are external intelligence sources whose data can change over time.

## 5. Prerequisites
Python 3.12+, Git, pip, pip-audit 2.10.1 (CI reference), Trivy 0.77.0 for image-level SBOM generation, and network access to package/advisory sources. Use an isolated environment.

## 6. Starter Environment
- `fixtures/requirements.insecure.txt`: vulnerable urllib3 1.25.8 fixture.
- `fixtures/requirements.baseline.txt`: patched urllib3 2.8.0 fixture.
- The Academy CI generates CycloneDX and SPDX inventories from the hardened SecureBank image; this is distinct from a Python environment inventory.

## 7. LEARN — Context
SCA identifies known advisories associated with packages. Presence does not alone prove reachability or exploitability; absence does not prove safety. Record advisory source and update time because vulnerability intelligence is dynamic.

## 8. BUILD — Implementation
Create and activate a disposable environment, install the pinned scanner, then audit the vulnerable manifest:
```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install "pip-audit==2.10.1"
pip-audit -r labs/L03-02-dependency-sca/fixtures/requirements.insecure.txt --format=json --output sca-insecure.json
pip-audit -r labs/L03-02-dependency-sca/fixtures/requirements.baseline.txt --format=json --output sca-baseline.json
```
On PowerShell activate with `.venv\Scripts\Activate.ps1`. Never install vulnerable packages globally.

## 9. VALIDATE — Evidence
The vulnerable fixture must report at least one advisory; the patched fixture must produce valid JSON with no advisory for the fixture package. Do not assert a fixed CVE count. Record pip-audit version, advisory source/update time, package version, advisory ID, fixed version, direct/transitive status, report hashes and commit.

## 10. BREAK — Controlled Failure
Pin the vulnerable version again after remediation or remove the lock constraint. The scanner should detect the regression. Keep this exercise inside the disposable environment.

## 11. FIX — Diagnosis and Remediation
Identify the affected range and supported fixed release, update the manifest/lock, recreate the environment and rerun SCA. Explain compatibility and deployment impact; do not suppress a finding solely because reachability is uncertain.

## 12. EXPLAIN — Engineering Reasoning
Explain why dependency presence, reachability, exploitability and business risk are different questions. Explain why advisory feeds and expected CVE counts are not deterministic test oracles.

## 13. CHALLENGE — Independent Engineering
Choose a transitive dependency finding. Submit the dependency path, advisory evidence, affected range, reachability analysis, patch/exception decision, regenerated inventory and retest record.

## 14. SOLUTION — Reference Implementation
The patched baseline fixture and Academy CI assertions provide the reference behavior. A clean result means the selected fixture is patched; it is not a general statement that the application is vulnerability-free.

## 15. CLEANUP
Deactivate and remove the virtual environment, delete temporary reports after hashing sanitized evidence, and remove temporary image tags. Do not commit raw environment dumps.

## 16. Evidence Checklist
- [ ] Exact commit, OS/build and tool versions recorded.
- [ ] Vulnerable and patched manifests audited.
- [ ] Advisory source and timestamp recorded.
- [ ] Direct/transitive and reachability assessment documented.
- [ ] SBOM format, generator, image digest and hashes recorded where applicable.
- [ ] Remediation retested and cleanup verified.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| pip-audit cannot resolve | Resolver/network log | Package index or proxy unavailable | Verify configured index/proxy; record BLOCKED if unavailable |
| Unexpected advisory count | Advisory timestamp and JSON | Feed update or dependency drift | Review the advisory; avoid fixed-count assertions |
| Patched fixture still flags | Package/version path | Transitive vulnerable package remains | Inspect resolved tree and update the actual dependency |
| SBOM inventory empty | Generator output and image ID | Wrong image/tag or unsupported scan target | Verify image exists and scan exact digest |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Execute resolver-backed scans on both snapshots, record OS/build, Python/pip/pip-audit versions, advisory source/time, positive/negative outcomes, SBOM generation where supported, cleanup and hashed evidence. Network/advisory outages are BLOCKED, not PASS. GitHub Actions results remain separate.

## Definition of Done
The learner provides reproducible positive/negative SCA results, a defensible triage decision, patched dependency evidence, an SBOM where required and verified cleanup.
