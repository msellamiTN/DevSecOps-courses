# L03-01 — Source Code Security Testing with Semgrep

> **Status:** BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank's transaction API is reviewed before release. The team needs repeatable source-level detection and remediation evidence without treating scanner output as proof of exploitability.

## 2. Mission
Detect unsafe source patterns, explain the data flow, remediate them and prove that the fixed implementation no longer triggers the training rules.

## 3. Learning Objectives
- Explain SAST scope, source/sink and rule confidence.
- Run Semgrep against positive and negative fixtures.
- Triage false positives and document exploit preconditions.
- Remediate a finding and produce a reproducible retest record.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Dev[Developer workspace] -->|untrusted source changes| Repo[Reviewed source repository]
  Repo -->|read-only checkout| Scan[Semgrep rule engine]
  Scan --> Findings[Finding report]
  Findings --> Gate[Fail-closed finding policy]
  Gate -->|pass| Review[Human code review]
  Gate -->|block| Fix[Remediation]
  Fix --> Scan
```
The source repository is untrusted input to the scanner. Reports may contain source excerpts; sanitize them before sharing.

## 5. Prerequisites
Python 3.12+, Git, Semgrep CLI 1.188.0 (CI reference), shell or PowerShell, and a repository checkout. No elevated privileges or external target are required.

## 6. Starter Environment
- `fixtures/vulnerable_app.py`: intentionally unsafe patterns.
- `fixtures/fixed_app.py`: remediation reference.
- `rules/python-security.yml`: local training rules.
- Keep generated reports outside tracked source unless sanitized.

## 7. LEARN — Context
SAST inspects source without executing the application. A match is a lead for review, not a confirmed exploitable vulnerability. Rule precision depends on syntax, language support, context and coverage.

## 8. BUILD — Implementation
Run the scanner against both fixtures:
```bash
semgrep scan --config labs/L03-01-sast-semgrep/rules/python-security.yml --json labs/L03-01-sast-semgrep/fixtures/vulnerable_app.py
semgrep scan --config labs/L03-01-sast-semgrep/rules/python-security.yml --json labs/L03-01-sast-semgrep/fixtures/fixed_app.py
```
Record the rule ID, file/line, severity, confidence, source, sink and remediation. Add a rule only when its intent and limitations are documented.

## 9. VALIDATE — Evidence
The vulnerable fixture must trigger the intended rule; the fixed fixture must not. Preserve Semgrep version, command, exit status, JSON report hash and the exact repository commit. CI's deterministic positive/negative fixtures are separate from clean workstation VM evidence.

## 10. BREAK — Controlled Failure
Temporarily weaken or disable the rule, or introduce a second unsafe sink. Demonstrate that the expected detection changes. Do not alter the baseline evidence.

## 11. FIX — Diagnosis and Remediation
Use **SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**. Correct the unsafe data flow (for example, contextual output encoding or parameterized data access), then rerun both fixtures.

## 12. EXPLAIN — Engineering Reasoning
Explain what the rule detects, what it misses, how attacker-controlled input reaches a sink, why a finding may be false-positive, and why a clean scan is not proof of security.

## 13. CHALLENGE — Independent Engineering
Add a rule for unsafe subprocess invocation. Submit positive and negative fixtures, rule rationale, expected result, false-positive discussion and regression evidence. Do not copy the reference solution before completing the task.

## 14. SOLUTION — Reference Implementation
The instructor reference is `rules/python-security.yml` plus `fixtures/fixed_app.py`. Compare rule behavior and remediation rationale only after the independent challenge.

## 15. CLEANUP
Remove generated reports that contain source fragments, temporary virtual environments and challenge variants. Confirm no credentials or sensitive source data were added to Git.

## 16. Evidence Checklist
- [ ] Exact commit, OS, architecture and Semgrep version recorded.
- [ ] Vulnerable fixture detected with expected rule ID.
- [ ] Fixed fixture produces no target finding.
- [ ] Controlled failure and recovery documented.
- [ ] Remediation and retest evidence hashed.
- [ ] Reports sanitized and cleanup verified.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| No finding | Rule output and fixture diff | Rule path/config mismatch or pattern drift | Check config path and test a known positive fixture |
| Fixed fixture still matches | Match span and code context | Rule too broad or remediation incomplete | Refine rule or fix the actual source-to-sink path |
| Invalid YAML | Parser line/column | Indentation/schema error | Validate rule YAML before scanning |
| Report leaks source | JSON contains code excerpts | Raw report shared externally | Sanitize or retain privately |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** GitHub Actions CI evidence does not satisfy this workstation matrix. Execute the learner path on both snapshots, capture OS/build, architecture, commit, tool versions, commands, positive/negative results, cleanup and SHA-256 evidence. Record PASS/FAIL/BLOCKED/NOT RUN per platform; never infer Windows success from Linux CI.

## Definition of Done
Both fixtures behave as expected, the learner explains rule coverage and residual risk, the independent challenge is evidenced, reports are sanitized and cleanup is verified.
