# Data2AI Academy — Lab Standard

## Required structure

~~~text
lab-XX/
├── README.md
├── starter/
├── practice/
├── broken/
├── validation/
├── challenge/
└── solution/
~~~

## Required learner-facing sections

1. Business Scenario
2. Mission
3. Learning Objectives
4. Architecture and Trust Boundaries
5. Prerequisites
6. Starter Environment
7. LEARN — minimum concepts required
8. BUILD — implementation
9. VALIDATE — evidence and automated checks
10. BREAK — controlled failure
11. FIX — diagnosis and remediation
12. EXPLAIN — design reasoning and trade-offs
13. CHALLENGE — independent engineering task
14. SOLUTION — reference implementation, separated from learner flow
15. CLEANUP
16. Evidence Checklist
17. Troubleshooting
18. GitHub-Hosted VM Validation — platform, exact commit, VM profile, execution evidence and cleanup result

## Troubleshooting contract

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

## Non-negotiable rules

- Never expose the reference solution before the independent challenge.
- Validators must test the intended security contract, not only syntax or process exit status.
- Break/Fix must be reproducible, bounded and safe.
- DAST and exploit demonstrations must target only the intentionally vulnerable local or ephemeral training application.
- Never request or commit production secrets, real personal data or private keys.
- Every resource and credential created by a lab must have a cleanup or revocation path.
- Security findings must be explained with severity, exploitability, applicability, remediation and residual risk.
- Dynamic vulnerability feeds must not be used as the sole basis for deterministic expected CVE counts.
- Every lab must declare its status: SCAFFOLD, BUILDING, VALIDATED or READY.
- Static/unit CI and runtime VM results must be reported separately. A mocked unit test is not a runtime VM pass; an actual GitHub-hosted Actions VM executing the lab and its services is valid VM evidence.
- VALIDATED requires the declared GitHub-hosted VM and operational gates with retained, sanitized evidence.
- If a VM is unavailable, record BLOCKED/NOT RUN and continue independent work; never fabricate evidence.

## Lab status

- **SCAFFOLD:** specification exists; execution incomplete.
- **BUILDING:** implementation and tests are in progress.
- **VALIDATED:** executable implementation, automated checks, documented GitHub-hosted VM execution and operational checks pass in the declared environment.
- **READY:** learner, instructor, security, Break/Fix, Challenge, cleanup, VM platform matrix and release gates pass.

See [Real Environment and VM Validation Protocol](real-environment-validation.md) for mandatory execution gates and evidence requirements.
