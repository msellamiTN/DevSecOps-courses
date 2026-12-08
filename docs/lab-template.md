---
title: "Data2AI Academy Lab Template"
---

# Lab XX-YY — Mission title

> **Status:** SCAFFOLD · **Level:** Foundation / Practitioner / Advanced · **Duration:** To be measured

## 1. Business Scenario

Describe the business context, system boundary and why this engineering task matters. Then include the release-project context block (required): the lab's phase in the SecureBank release (`Phase N/5 — <name>`), a one-paragraph situation narrative, and the artifact hand-off (`In:` inputs from prior phases, `Out:` artifacts later phases consume), linking to `../../docs/scenario-based-labs.md`.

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

Describe the starter files (`starter/`), working directory (`practice/`), broken fixtures (`broken/`), and local grader (`validation/verify.py`). Never include real secrets.

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits (no-op if clean)
git checkout main && git pull                  # sync the latest course content
git switch -c practice/LXX-YY 2>/dev/null || git switch practice/LXX-YY  # create or reuse your branch
git merge main --no-edit                       # carry the latest fixes onto it
```

## 7. LEARN — Context

Provide the minimum concepts required to make engineering decisions. Explain terms and limitations.

## 8. BUILD — Step-by-Step Tasks

Break implementation into numbered tasks (`### Task 1`, `### Task 2`, ...). For each task specify:
- **Working directory & Target file:** exact path inside `practice/`.
- **Create / Edit:** exact file content or diff and why each control matters.
- **Configure / Build / Run:** exact command.
- **Verify:** exact verification command and expected output.
- **Hint:** collapsible `<details><summary>Hint — ...</summary>` block (never mkdocs `???` — lab READMEs render on GitHub).

## 9. VALIDATE — Automated Self-Check

Run the local lab grader against `practice/`:

```bash
python3 labs/LXX-YY-<name>/validation/verify.py --target practice | tee practice/validation-evidence.txt
```

Provide expected `[PASS]` markers and explain how to interpret failures. Distinguish illustrative output from deterministic fixtures. Recording the grader output under `practice/` keeps an auditable evidence trail for each step.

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
