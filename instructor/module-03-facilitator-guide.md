# Instructor Guide — Module 03 Application Security Engineering

## Delivery intent

Teach the learner to interpret evidence and make defensible security decisions, not to maximize scanner counts. The three labs use synthetic source, dependency and runtime fixtures.

## Before class

- Confirm Semgrep CLI version and local rule syntax.
- Prepare a disposable Python virtual environment for SCA.
- Resolve and record an OWASP ZAP image digest; verify it starts and can reach only the loopback training target.
- Confirm learner machines can run the local server and Docker Desktop/Engine.
- Review the safety contract: no public or client target scanning.
- Ensure report redaction and cleanup instructions are visible.

## Facilitation sequence

1. Ask learners to draw trust boundaries and identify attacker-controlled input.
2. In SAST, require explanation of source, sink, context and false-positive conditions.
3. In SCA, distinguish package presence, reachability, exploitability, patch availability and operational compatibility.
4. In DAST, keep the target local and passive by default. Ask learners to map alerts to requirements and validate them manually.
5. Review the normalized finding register. Require owner, severity, evidence, remediation and retest state.
6. Run the independent challenge without exposing the solution until the learner submits evidence.

## Critical failure conditions

- Any scan targets a non-local system without explicit written authorization.
- Vulnerable sample application is exposed on a non-loopback interface.
- Learner commits credentials or sensitive scan payloads.
- A finding is closed without a documented retest.
- A scanner result is treated as proof without validation.

## Assessment rubric

| Dimension | Weight |
|---|---:|
| Threat model and security requirement mapping | 15% |
| SAST detection, interpretation and remediation | 20% |
| SCA inventory and contextual triage | 20% |
| DAST safety, interpretation and retest | 20% |
| Finding register and policy gate | 15% |
| Cleanup and technical defense | 10% |

Pass threshold: 70%, with no critical safety failure. A safety failure requires remediation and reassessment regardless of numeric score.

## Status

**Status: BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run).** GitHub-hosted Actions results are retained as CI/runtime evidence only. Run [#152](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47577619122) passed the integrated automated toolchain. Before VALIDATED, execute the complete lab sequence on clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM snapshots, verify local ZAP networking and cleanup, inspect evidence redaction, and retain per-lab evidence. Cohort feedback remains a separate READY gate.

## Self-paced knowledge-check answer key and rubric

### Expected answers

1. **SAST:** identify source, sink, unsafe data flow, rule ID and false-positive conditions; remediate contextually and prove the fixed fixture no longer triggers.
2. **SCA:** distinguish direct/transitive dependency, installed/shipped package, reachability and exploitability; identify advisory source, affected range and fixed version. Do not equate a CVE count with risk.
3. **DAST:** scan only the loopback SecureBank target using passive baseline; map alerts to requirements, validate manually, remediate and retest. Public/client/production scanning is an automatic safety failure.
4. **Finding policy:** Critical, High and unknown/missing severity block; accepted lower severities still require context, owner and disposition.
5. **Evidence:** preserve tool versions, exact commit, report hashes, remediation commit, retest result and cleanup proof.

### Scoring rubric

| Criterion | Weight | Full-credit evidence |
|---|---:|---|
| Threat and trust-boundary reasoning | 15% | Correct assets, attacker-controlled inputs and boundaries |
| SAST interpretation/remediation | 20% | Reproducible finding, contextual fix and clean retest |
| SCA contextual triage | 20% | Dependency path, affected range, reachability and patch decision |
| DAST safety and retest | 20% | Loopback-only passive scan, justified findings and retest |
| Finding register/policy | 15% | Fail-closed severity handling, ownership and traceability |
| Cleanup and defense | 10% | Verified cleanup and defensible residual-risk explanation |

Pass: 70% minimum and no critical safety failure. Safety failures require remediation and reassessment regardless of score.
