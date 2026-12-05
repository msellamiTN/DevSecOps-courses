# L03-01 — Source Code Security Testing with Semgrep

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Detect a deliberately unsafe source pattern, understand the finding, remediate it and demonstrate a clean retest using a local Semgrep rule.

## Prerequisites

- Python 3.12+
- Semgrep CLI (record the exact installed version)
- Repository cloned locally

## Build

Inspect:
- `fixtures/vulnerable_app.py` — intentionally unsafe interpolation and reflected HTML.
- `rules/python-security.yml` — training rule set.
- `fixtures/fixed_app.py` — remediation reference.

Run Semgrep against the vulnerable fixture:

```bash
semgrep scan --config labs/L03-01-sast-semgrep/rules/python-security.yml --json labs/L03-01-sast-semgrep/fixtures/vulnerable_app.py
```

Repeat against the fixed fixture. The selected training rule should no longer match.

## Explain

For each result, record rule ID, file/line, severity, confidence, source/sink, exploit preconditions, impact, fix and retest evidence. A SAST alert is a hypothesis to validate, not proof of exploitability.

## Break / Fix / Challenge

- Break: change the unsafe sink so it is no longer detected; explain why scanner coverage changed.
- Fix: use contextual HTML escaping and parameterized data access patterns.
- Challenge: add a second rule for unsafe subprocess invocation and test both positive and negative examples.

## Cleanup

No service is started. Remove generated JSON reports if they contain source fragments before sharing them.