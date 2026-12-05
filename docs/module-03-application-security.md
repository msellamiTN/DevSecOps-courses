# Module 03 — Application Security Engineering

> **Status: BUILDING** — specification and local training fixtures are being implemented. Tool execution, CI integration and workstation pilots are separate validation gates.

## Business scenario: SecureBank API

A team is delivering a small customer-profile API. The release contains source-code risks, vulnerable third-party dependencies and runtime weaknesses. Learners act as application security engineers: they must detect, prioritize, remediate and retest issues without scanning systems outside the isolated lab.

## Outcomes

By the end of this module, learners can:
1. Translate selected OWASP ASVS and WSTG concepts into verifiable security requirements.
2. Run and interpret Semgrep SAST with a governed local rule set.
3. Inventory dependencies and interpret Software Composition Analysis (SCA) findings.
4. Run OWASP ZAP against an explicitly authorized local training target.
5. Normalize findings, assign ownership and severity, record exceptions and retest evidence.
6. Build a CI policy gate that fails safely and does not leak secrets or report payloads.

## Scope and timebox

**7 guided hours** (provisional; cohort pilot required).

| Segment | Duration | Evidence |
|---|---:|---|
| Application threat model and security requirements | 45 min | Data-flow and abuse-case notes |
| SAST with Semgrep | 90 min | JSON findings and fixed source diff |
| SCA and dependency governance | 90 min | Dependency inventory and triage record |
| DAST with OWASP ZAP | 120 min | Local scan report and retest |
| Findings normalization and CI gate | 60 min | Machine-readable register and gate result |
| Independent challenge and cleanup | 35 min | Challenge evidence and cleanup check |

## Reference architecture

```mermaid
flowchart LR
  Dev[Developer commit] --> SAST[Semgrep SAST]
  Dev --> SCA[Dependency inventory and SCA]
  SAST --> Norm[Finding normalizer]
  SCA --> Norm
  App[Isolated SecureBank training API] --> ZAP[OWASP ZAP baseline]
  ZAP --> Norm
  Norm --> Gate[Severity and policy gate]
  Gate -->|Pass| Review[Human review and release]
  Gate -->|Fail| Fix[Remediate and retest]
  Fix --> Dev
```

## Trust boundaries and safety

- The vulnerable API is a deliberately unsafe, synthetic training target. Bind it to loopback only.
- ZAP is permitted to target only the local application started by this lab in the isolated lab network.
- Never scan public URLs, client systems, production environments or any host without explicit written authorization.
- Do not put real credentials, personal data or production records in fixtures.
- Reports can contain request/response fragments. Treat them as sensitive, redact before sharing, and retain only the minimum evidence.
- The vulnerable implementation is never a deployment template.

## Security requirements

| ID | Requirement | Verification |
|---|---|---|
| AS-01 | Untrusted input is validated and encoded for its output context | Unit and SAST retest |
| AS-02 | SQL statements use parameterized queries | Code review and SAST rule |
| AS-03 | Dependencies are pinned and reviewed | Lockfile and SCA inventory |
| AS-04 | Runtime responses include baseline security headers | DAST and HTTP checks |
| AS-05 | Error responses do not expose stack traces or internals | DAST and negative test |
| AS-06 | Findings have stable IDs, severity, owner and disposition | Finding register validation |
| AS-07 | A release gate blocks unresolved Critical/High findings | Deterministic policy tests |
| AS-08 | Accepted risk is explicit, owned, time-bounded and reviewable | Exception review |

## Lab sequence

1. [L03-01 — SAST with Semgrep](https://github.com/msellamiTN/DevSecOps-courses/tree/module-03-application-security/labs/L03-01-sast-semgrep)
2. [L03-02 — Dependency and SCA review](https://github.com/msellamiTN/DevSecOps-courses/tree/module-03-application-security/labs/L03-02-dependency-sca)
3. [L03-03 — DAST with OWASP ZAP](https://github.com/msellamiTN/DevSecOps-courses/tree/module-03-application-security/labs/L03-03-dast-zap)
4. [Instructor facilitator guide](https://github.com/msellamiTN/DevSecOps-courses/blob/module-03-application-security/instructor/module-03-facilitator-guide.md)
## Finding lifecycle

`DETECT → NORMALIZE → DEDUPLICATE → TRIAGE → ASSIGN → REMEDIATE → RETEST → CLOSE`

A finding is not closed because a scanner no longer reports it alone. The owner records the code/configuration change, retest method, tool/version and evidence reference. False positives require rationale and reviewer; risk acceptance requires expiry and compensating controls.

## Policy gate

The training policy blocks unresolved Critical and High findings. Medium and Low findings are recorded for review. Secrets are always blocking. The gate is intentionally conservative and is not a substitute for human application-security review. The current normalizer maps Semgrep ERROR to HIGH and defaults dependency advisories without severity metadata to HIGH; calibrate source-specific severity mappings before production use.

## Acceptance criteria

- [ ] Semgrep detects the intentionally vulnerable source fixture and the fixed source no longer triggers the selected rule.
- [ ] Dependency inventory is generated from a pinned manifest; known vulnerabilities are reviewed with reachability and exploitability context.
- [ ] ZAP targets only the isolated local application; report is retained with scanner metadata.
- [ ] Findings from all three sources can be normalized into a common register.
- [ ] Policy unit tests prove Critical/High blocking and deterministic pass/fail behavior.
- [ ] Remediation includes a retest and evidence reference.
- [ ] Cleanup stops and removes all lab containers/processes and temporary reports.

## Status and limitations

Module 03 is **BUILDING**. This specification and training assets do not imply that Semgrep, SCA or ZAP have passed CI or learner workstation validation. The course remains BUILDING; READY requires instructor review, clean Windows/WSL2 and Linux pilots, cohort feedback and verified cleanup.
