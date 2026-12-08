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

1. Business Scenario — must include the release-project context block: `Phase N/5` marker, situation narrative, `In:`/`Out:` artifact hand-off, and a link to `docs/scenario-based-labs.md`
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
18. Real VM Validation — GitHub-hosted runtime profile, clean workstation profiles, exact commit, execution evidence, Break/Fix, recovery and cleanup result

## 8. BUILD — implementation (Linux Foundation self-paced task standard)

Every lab's `BUILD` section must guide a self-paced learner step-by-step without an instructor using numbered tasks (`### Task 1`, `### Task 2`, ...):

- **Isolated workspace & Git branch:** Begin with explicit main-sync + branch commands so starter/reference files stay untouched and the learner always starts on the latest content:
  ```bash
  cd "$(git rev-parse --show-toplevel)"
  git stash push -m "wip: stray tracked edits"   # parks accidental edits (no-op if clean)
  git checkout main && git pull
  git switch -c practice/LXX-YY 2>/dev/null || git switch practice/LXX-YY
  git merge main --no-edit
  ```
  Never bare `git checkout -b` (dies on re-run) or `-B` (silently destroys prior work).
- **Explicit file operations:** State the working directory, exact target file path under `practice/`, and whether to create or edit it.
- **cwd-proof commands:** Learners paste blocks from arbitrary directories — anchor repo-relative paths to the repo root (`cd "$(git rev-parse --show-toplevel)/labs/<LAB>/..."`), never assume the caller sits at the root.
- **Incremental Build → Test → Verify:** Each task ends with a verification command and realistic expected output (explicitly distinguishing dynamic SHAs/timestamps from deterministic markers).
- **Recorded evidence per step:** Each Verify output and the final grader result must be saved under `practice/` (e.g. `... | tee practice/validation-evidence.txt`), so a learner produces an auditable trail, not just terminal scrollback.
- **Progressive hints:** Use collapsible `<details><summary>Hint — ...</summary>` blocks so learners can unblock themselves without jumping to `solution/`. Lab READMEs are read on **GitHub** (the site nav links to the repo tree, not rendered pages), so mkdocs `???`/`!!!` admonitions must not be used — they render as literal text there.
- **Self-contained file creation:** Every file a learner must create or edit shows its **full content inline** in a fenced code block, followed by the exact editor invocation and save keys (`code file` → paste → `Ctrl+S`; `nano` as fallback). Learners never have to open `starter/` or `solution/` to get code — folder copies (`cp starter/...` / `cp solution/...`) belong in collapsed `<details>` fallbacks only. The `solution/` directory remains for instructor reference, not learner navigation.
- **Grader-aligned task numbers:** `### Task N` numbering must match the task numbers `validation/verify.py` reports (`Task 2 — ...` check labels), so a `[FAIL]` line maps 1:1 to the step the learner must redo.
- **Local self-grader:** Provide `validation/verify.py` (cross-platform Python 3.12+ standard library) that grades `practice/` per task with actionable `[PASS]` / `[FAIL]` diagnostics.

## Validation gates

| Gate | Required evidence | Does not prove |
|---|---|---|
| G0 — Static | Documentation, schema, formatting and source checks | Runtime behavior |
| G1 — CI | Unit tests, deterministic fixtures and security checks | Real service or host behavior |
| G2 — GitHub-hosted runtime VM | Actual learner commands and ephemeral services executed on Actions VM | Clean learner workstation behavior |
| G3 — Clean workstation VM matrix | Full lab path on clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop snapshots | Cohort readiness |
| G4 — Operational | Break/Fix, recovery, idempotency where applicable, and verified cleanup | Pedagogical readiness |
| G5 — Cohort | Instructor and learner pilot, timing, reproducibility and feedback | Not applicable |

A GitHub-hosted runner is a real VM for G2 when it executes the lab's actual commands and services. It is **not** a substitute for G3. A mocked unit test is G1 only. A Windows Actions runner does not prove WSL2 or Docker Desktop behavior unless those exact components are installed and exercised, and still does not replace the clean Windows 11 workstation snapshot.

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
- Static/unit CI, GitHub-hosted runtime VM results and clean workstation VM results must be reported separately.
- **VALIDATED** requires G0, G1, G2, G3 and applicable G4 gates, with retained, sanitized evidence from both clean workstation snapshots.
- **READY** additionally requires G5 cohort review and all learner/instructor/release gates.
- If a VM is unavailable, record BLOCKED/NOT RUN and continue independent work; never fabricate evidence.
- Do not infer Windows 11 + WSL2 + Docker Desktop success from a Windows Actions runner or Linux CI result.

## Lab status

- **SCAFFOLD:** specification exists; execution incomplete.
- **BUILDING:** implementation and tests are in progress, or any required VM/operational gate is NOT RUN.
- **VALIDATED:** executable implementation, automated checks, GitHub-hosted runtime execution, both clean workstation VM profiles and operational checks pass with retained, sanitized evidence.
- **READY:** VALIDATED plus learner, instructor, security, Break/Fix, Challenge, cleanup, cohort and release gates pass.

See [Real Environment and VM Validation Protocol](real-environment-validation.md) for the mandatory execution sequence, evidence contract and status rules.
