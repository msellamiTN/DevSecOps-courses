# Triage summary — module 03 findings

Six findings normalized across SAST, SCA and DAST, each mapped to an OWASP ASVS requirement so a third party can verify the disposition.

- **CRITICAL (1):** SAST-002 SQL concatenation → ASVS V5.3.4 → fix (parameterized).
- **HIGH (3):** SAST-001 / DAST-002 XSS pair → ASVS V5.3.3 → fix (escape output); SCA-001 urllib3 → ASVS V14.2.1 → fix (pin 2.8.0).
- **MEDIUM (2):** SCA-002 requests → ASVS V14.2.1 → mitigate (pin + retest); DAST-001 CSP → ASVS V14.4.3 → fix (header).

Every finding carries the evidence that proves its disposition — reproduction steps and post-fix scan output.
