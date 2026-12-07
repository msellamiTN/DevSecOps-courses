---
title: "Data2AI Academy Lab Template"
---

# Lab XX-YY — Mission title

> **Status:** SCAFFOLD · **Level:** Foundation / Practitioner / Advanced · **Duration:** To be measured

## 1. Business Scenario

Describe the business context, system boundary and why this engineering task matters.

## 2. Mission

State the outcome the learner must build. Use observable, testable language.

## 3. Learning Objectives

By the end of this lab, the learner can:
- ...
- ...
- ...

## 4. Architecture and Trust Boundaries

Include a Mermaid diagram where it improves understanding. Identify assets, identities, data flows and trust boundaries.

## 5. Prerequisites

List operating system, tool versions, permissions, network requirements, resource profile and prior labs.

## 6. Starter Environment

Describe the starter files, fixtures, environment variables and initial state. Never include real secrets.

## 7. LEARN — Context

Provide the minimum concepts required to make engineering decisions. Explain terms and limitations.

## 8. BUILD — Implementation

Describe the task and expected files. Explain the intent of commands; do not turn the lab into unexplained copy/paste.

## 9. VALIDATE — Evidence

Provide exact commands, expected evidence, automated validation and interpretation criteria. Distinguish illustrative output from deterministic fixtures.

## 10. BREAK — Controlled Failure

Introduce a reproducible, bounded failure. State the symptom but do not reveal the fix.

## 11. FIX — Diagnosis and Remediation

Use: **SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**.

## 12. EXPLAIN — Engineering Reasoning

Ask the learner to explain trade-offs, false positives, false negatives, residual risk and operational impact.

## 13. CHALLENGE — Independent Engineering

Change the scenario or constraints. Specify requirements, acceptance criteria and expected evidence only. Do not provide implementation steps.

## 14. SOLUTION — Reference Implementation

Store instructor/reference material separately from the learner path. Include rationale and alternative valid solutions.

## 15. CLEANUP

Revoke credentials, remove containers and volumes created by the lab, remove temporary files and verify cleanup.

## 16. Evidence Checklist

- [ ] Environment and tool versions recorded.
- [ ] Exact repository commit SHA recorded.
- [ ] Implementation artifact submitted.
- [ ] CI validation output captured separately.
- [ ] GitHub-hosted VM execution and runtime state captured.
- [ ] Break/Fix diagnosis documented.
- [ ] Challenge completed independently.
- [ ] Security-sensitive values redacted.
- [ ] Cleanup verified and evidence hashed.

## 17. Troubleshooting

For each issue, document symptom, evidence, diagnosis, root cause, fix, validation and prevention.

## 18. GitHub-Hosted VM Validation

Record the GitHub-hosted runner label, image/OS build, architecture, CPU, RAM, disk, network profile, exact commit SHA, workflow run URL and tool versions. Execute the learner path on the ephemeral Actions VM, capture positive and negative paths, verify recovery, repeat critical steps where required, and prove cleanup. Upload sanitized evidence as a bounded-retention artifact. Report each gate as PASS, FAIL, BLOCKED or NOT RUN.

Use the [Real Environment and VM Validation Protocol](real-environment-validation.md). Never claim a runtime VM pass from mocked/unit CI-only evidence.

## Definition of Done

The learner has implemented the mission, proved the security contract in automated checks and on the declared GitHub-hosted VM profile, diagnosed and repaired the controlled failure, completed the independent challenge, explained the engineering decisions, captured sanitized evidence and cleaned up safely.
