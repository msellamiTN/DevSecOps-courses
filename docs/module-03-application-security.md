# Module 03 — Application Security Testing: SAST, SCA and DAST

> **Status:** SCAFFOLD · **Target duration:** 7 hours · **Level:** Practitioner

## Mission
Build a repeatable application security testing workflow that detects, triages, remediates and retests weaknesses in an authorized training application.

## Competencies
Learners can distinguish SAST, SCA and DAST; configure a static rule set; inspect dependency risk; run dynamic tests against a local target; and prioritize findings using evidence and context.

## Lesson sequence
1. Secure SDLC, OWASP ASVS and OWASP Web Security Testing Guide.
2. SAST concepts, Semgrep rules, data flow and rule tuning.
3. Software composition analysis, dependency graphs and transitive risk.
4. DAST concepts, OWASP ZAP baseline/active scan distinctions and scope control.
5. Finding triage: severity, confidence, reachability, exploitability and business impact.
6. Remediation, regression tests and retest evidence.
7. False positives, false negatives and limits of automated testing.

## Labs
- L03-01 — Detect and remediate insecure source patterns.
- L03-02 — Analyze vulnerable direct and transitive dependencies.
- L03-03 — Run DAST against an isolated training application.

## Evidence
SAST/SCA/DAST reports, finding triage register, code or configuration remediation, and retest evidence.

## Exit criteria
Learner can explain which class of weakness each testing method can and cannot detect and can defend a remediation priority.

## Safety boundary
DAST must target only the supplied local or ephemeral application. Active testing is prohibited against public or third-party systems unless explicit authorization and scope are documented.