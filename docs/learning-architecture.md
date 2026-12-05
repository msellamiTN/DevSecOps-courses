# Learning Architecture Document (LAD)

## 1. Design philosophy

The course follows the Data2AI Academy model: build-first, self-paced, scenario-driven and evidence-based. Concepts support engineering action; practical labs are the primary learning unit.

## 2. Learning loop

**LEARN → BUILD → VALIDATE → BREAK → FIX → EXPLAIN → CHALLENGE → SOLUTION → CLEANUP**

The wider engineering loop is:

`BUSINESS SCENARIO → REQUIREMENTS → ARCHITECTURE → THREAT MODEL → ADR → DESIGN → BUILD → VALIDATE → BREAK → DIAGNOSE → FIX → EXPLAIN → AUTOMATE → OPTIMIZE → DEFEND`

## 3. Learning unit

Every learning unit is modeled as:

`COURSE × SCENARIO × CAPABILITY × FAILURE MODE × EVIDENCE`

A tool name alone is not a learning outcome. The learner must solve an engineering problem, demonstrate the capability, reason about failure and produce verifiable evidence.

## 4. Competency progression

| Stage | Learner capability |
|---|---|
| Understand | Explain concepts, threats and control objectives |
| Implement | Configure the tool and integrate it into a workflow |
| Validate | Prove the control works and interpret its output |
| Diagnose | Use evidence to isolate a controlled failure |
| Remediate | Fix the root cause and prevent recurrence |
| Engineer | Adapt the control to a changed scenario and defend trade-offs |

## 5. Delivery layers

- **Learner layer:** objectives, scenario, instructions, hints, challenge and evidence checklist.
- **Instructor layer:** facilitation plan, timing, expected outcomes, hint ladder, common failure modes, rubric and reference solution.
- **Engineering layer:** starter files, fixtures, scripts, validation, reset, cleanup and CI.
- **Documentation layer:** source Markdown, generated course site and release notes.

## 6. Assessment strategy

Formative checks occur within each module. Summative assessment combines practical lab evidence, knowledge checks, capstone implementation and oral technical defense. See the LAP.

## 7. Accessibility and localization

Use clear language, explain acronyms on first use, provide copyable commands with context, distinguish expected output from illustrative output, and keep English technical identifiers stable across localized materials.
