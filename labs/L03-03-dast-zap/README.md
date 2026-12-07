# L03-03 — Dynamic Application Security Testing with OWASP ZAP

> **Status:** BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) · Practitioner · 120 minutes

## 1. Business Scenario
SecureBank needs runtime security feedback against its transaction API before release. Testing must be isolated, authorized and repeatable.

## 2. Mission
Start the intentionally vulnerable local API, run a passive ZAP baseline, interpret and remediate findings, then prove the retest and cleanup.

## 3. Learning Objectives
- Explain DAST coverage and passive-scan limitations.
- Isolate a vulnerable target to loopback.
- Run a pinned ZAP baseline and interpret alerts.
- Remediate a response-header issue and verify the change safely.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  App[SecureBank vulnerable API :8088] -->|loopback only| ZAP[OWASP ZAP passive baseline]
  ZAP --> Report[JSON / HTML report]
  Report --> Gate[Finding policy]
  Gate -->|block / investigate| Dev[Remediation]
  Dev --> App
```
The only target is the disposable local SecureBank application. ZAP and the application must share a controlled network path; no public, client or production endpoint is permitted.

## 5. Prerequisites
Python 3.12+, Docker Engine or Docker Desktop, pinned ZAP stable image digest documented below, curl, and permission to bind localhost port 8088. Active scanning is out of scope.

## 6. Starter Environment
- `app/vulnerable_server.py`: intentionally vulnerable API bound to `127.0.0.1:8088`.
- Create a local `reports/` directory.
- The app is a synthetic training fixture, never a production template.

## 7. LEARN — Context
DAST observes a running application from the outside. A passive baseline identifies selected issues but cannot prove absence of vulnerabilities or replace code review, SAST, SCA or manual validation.

## 8. BUILD — Implementation
Start the app:
```bash
python labs/L03-03-dast-zap/app/vulnerable_server.py
curl -i http://127.0.0.1:8088/health
```
The CI reference pins ZAP stable to Linux AMD64 manifest digest `sha256:5ca82326d46caeb263d64ace43af453219ba1c86375017d079b315680e24e2d7`. On Linux:
```bash
docker pull zaproxy/zap-stable@sha256:5ca82326d46caeb263d64ace43af453219ba1c86375017d079b315680e24e2d7
docker run --rm --network host -v "$PWD/reports:/zap/wrk:rw" zaproxy/zap-stable@sha256:5ca82326d46caeb263d64ace43af453219ba1c86375017d079b315680e24e2d7 zap-baseline.py -t http://127.0.0.1:8088 -J zap-report.json -I
```
For Docker Desktop, do not assume Linux `--network host` semantics. Use an isolated Docker network or documented host gateway, verify connectivity, and retain the loopback-only target restriction.

## 9. VALIDATE — Evidence
Capture ZAP image digest/version, target URL, UTC time, report, policy decision and SHA-256. Confirm that only the local fixture was contacted. Review alert risk, confidence, evidence and affected route. The common gate blocks Critical, High and unknown/missing severity.

## 10. BREAK — Controlled Failure
Remove the intended response header or reintroduce an unsafe response behavior. The passive baseline should surface the configured observable issue. Do not run active scans or change the target boundary.

## 11. FIX — Diagnosis and Remediation
Inspect the exact response and alert evidence, identify the missing control, update the fixture, rerun the passive baseline and compare before/after results. Confirm the target still binds only to loopback.

## 12. EXPLAIN — Engineering Reasoning
Explain why passive scanning is not exhaustive, why an alert needs validation, why a clean report is not proof of security, and why network isolation differs between Linux Docker Engine and Docker Desktop.

## 13. CHALLENGE — Independent Engineering
Produce a retest report with scanner image digest, target, date, findings before/after, remediation commit, report hashes, residual findings and explicit proof that no external target was scanned.

## 14. SOLUTION — Reference Implementation
The reference application is `app/vulnerable_server.py`; the instructor remediation adds appropriate security headers and contextual output encoding. Learners must complete the independent challenge before consulting the fix.

## 15. CLEANUP
Stop the API with Ctrl+C, remove the ZAP container and temporary reports after sanitizing evidence, and confirm port 8088 is no longer listening.

## 16. Evidence Checklist
- [ ] Exact commit, OS/build and Docker/ZAP versions recorded.
- [ ] Application bind address verified as 127.0.0.1.
- [ ] ZAP image digest and target URL recorded.
- [ ] Passive scan report and policy decision captured.
- [ ] Controlled failure, remediation and retest documented.
- [ ] No external target was scanned.
- [ ] Port/container cleanup verified and evidence hashed.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| ZAP cannot reach target | Container logs and curl output | Docker Desktop host-loopback mismatch | Use isolated network/host gateway and test reachability |
| Port 8088 occupied | Listener/process output | Stale server process | Stop the prior process; do not bind publicly |
| Empty report | ZAP log and target health | Wrong target path or app not ready | Check /health before scanning |
| Unexpected high-risk finding | Alert evidence and policy JSON | Real fixture behavior or scanner change | Validate manually; do not weaken policy blindly |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Run the complete learner path on both snapshots, prove loopback-only binding, Docker Desktop network reachability, passive scan, positive/negative finding gate, remediation, retest, port/container cleanup and hashed evidence. Do not claim Windows/WSL2 coverage from a Windows runner that did not execute WSL2 and Docker Desktop.

## Definition of Done
The passive scan is safely scoped, findings are interpreted and remediated, the retest is reproducible, external targets remain untouched and cleanup is verified.
