> **Status:** BUILDING (CI passed; VM not run) · **Level:** Foundation · **Duration:** 60–90 minutes (to be measured)

> **Status:** BUILDING · **Level:** Foundation · **Duration:** 60–90 minutes (to be measured)

## 1. Business Scenario

SecureBank is delivering a transaction API through source control, CI, an artifact registry and Kubernetes. Before implementing security controls, the team must identify what it protects, where trust changes and how attackers could cross those boundaries.

## 2. Mission

Create a structured STRIDE threat model, connect every threat to assets and trust boundaries, calculate risk consistently, assign control owners and explain residual risk.

## 3. Learning Objectives

- Identify assets, classifications, data flows and trust boundaries.
- Apply the six STRIDE threat categories without confusing threats with vulnerabilities.
- Score impact and likelihood using a declared 1–5 scale.
- Connect mitigations to specific threats and assign accountable owners.
- Validate a threat model as machine-readable engineering evidence.

## 4. System under analysis

```mermaid
flowchart LR
  PR[Contributor pull request] --> CI[GitHub Actions CI]
  CI --> REG[Container registry]
  REG --> SIGN[Signing and provenance]
  SIGN --> PROM[Promotion gateway]
  PROM --> K8S[Kubernetes API]
  K8S --> API[SecureBank API]
  API --> DB[(Transaction data)]
```

Trust boundaries exist between untrusted contributor input and protected workflows, build identity and registry, and the promotion receiver and Kubernetes API.

## 5. Prerequisites

- L00-01 workstation readiness.
- Basic GitHub Actions and software delivery lifecycle knowledge.
- Python 3.12 for the validator.

## 6. Starter Environment

- `starter/threat-model.template.json` — learner model template.
- `challenge/README.md` — independent extension task.
- `fixtures/securebank-threat-model.json` — complete illustrative model.
- `fixtures/incomplete-threat-model.json` — intentionally defective model.
- `scripts/module-00/threat_model_gate.py` — machine-readable validation gate.

## 7. LEARN — STRIDE and risk

STRIDE categories are Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service and Elevation of Privilege. A threat scenario describes an attacker goal and a path through a trust boundary. A mitigation is a control; a residual risk is what remains after the control.

Risk score is `impact × likelihood`, each scored 1–5. Ratings are Low (1–4), Medium (5–9), High (10–16) and Critical (17–25). The score supports prioritization; it is not a probability or a substitute for expert judgment.

## 8. BUILD — Create the model

1. Copy `starter/threat-model.template.json` into your working area and replace all placeholders.
2. Inventory assets and classify them.
3. Draw trust boundaries and state what crosses each boundary.
4. Map data flows between assets with protocol and data description.
5. Identify at least one threat per relevant STRIDE category.
6. Link each threat to known assets and trust boundaries.
7. Add concrete mitigations, an accountable owner and residual risk.
8. Calculate impact, likelihood, score and rating consistently.

## 9. VALIDATE — Evidence

Validate the complete example:

```bash
python scripts/module-00/threat_model_gate.py \
  --model labs/L00-02-threat-modeling/fixtures/securebank-threat-model.json
```

Expected: `status=PASS`.

Validate the incomplete example; it must exit 1 and report missing/invalid references, mitigation, ownership and risk-score issues:

```bash
python scripts/module-00/threat_model_gate.py \
  --model labs/L00-02-threat-modeling/fixtures/incomplete-threat-model.json
```

## 10. BREAK — Controlled Failure

Change a threat's asset reference to an unknown ID, change the STRIDE category to an invalid value, remove its mitigation or make the risk score inconsistent. The validator must reject the model.

## 11. FIX — Diagnosis

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

Correct the asset/boundary references, use a valid STRIDE category, add an actionable mitigation and recalculate the score/rating. Rerun the validator.

## 12. EXPLAIN — Engineering Reasoning

Explain why a control may mitigate more than one threat, why a high-risk threat can remain after mitigation, and why an unowned mitigation is not an operational control.

## 13. CHALLENGE — Independent Engineering

Add threats for repudiation, information disclosure, denial of service and elevation of privilege. Explain whether each scenario is applicable, what evidence would demonstrate the control, and which risks require architectural decisions rather than code fixes.

## 14. SOLUTION — Reference Model

The SecureBank fixture is an illustrative reference model. It is not a complete assessment of a real banking system. Learners must adapt scope, assets and threat scenarios to the actual architecture under analysis.

## 15. CLEANUP

No cloud resources, credentials or external targets are used. Remove temporary model variants and reports.

## 16. Evidence Checklist

- [ ] Asset inventory and classifications.
- [ ] Trust boundaries and data flows.
- [ ] STRIDE threats with unique IDs.
- [ ] Each threat references known assets and boundaries.
- [ ] Mitigations and accountable owners.
- [ ] Risk score and rating consistent.
- [ ] Residual risk recorded.
- [ ] Incomplete model rejected and corrected model accepted.

## 17. Troubleshooting

| Finding | Meaning | Remediation |
|---|---|---|
| Unknown asset reference | Threat references an undefined asset | Add the asset or correct the ID |
| Unknown boundary reference | Threat is not tied to a trust crossing | Define the boundary and reference it |
| Invalid STRIDE | Category is outside the STRIDE taxonomy | Select the applicable category |
| Risk score mismatch | Score differs from impact × likelihood | Recalculate and map the rating |
| Missing mitigation/owner | Risk has no actionable treatment owner | Add a concrete control and accountable role |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** [Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681) executed positive/negative threat-model fixtures and regression tests on Ubuntu 24.04, verified evidence hashes and uploaded sanitized evidence.

**G3 — clean workstation matrix: NOT RUN.** On both WS-LINUX-2404 and WS-WIN11-WSL2 snapshots, install/use the declared Python 3.12 environment, run the threat-model validator against the valid SecureBank model and intentionally incomplete model, verify the expected accept/reject outcomes, run the regression tests and hash the sanitized reports. Capture OS/build, architecture, Python version, exact commit, snapshot ID, commands, exit codes and cleanup. Windows PowerShell may invoke Python directly; no WSL2 behavior should be inferred unless the lab is executed inside WSL2.

The GitHub-hosted workflow is G2 evidence only. Until both clean workstation profiles pass and evidence is retained, keep the lab BUILDING.
## Definition of Done

The learner produces a complete threat model, demonstrates that the validator rejects inconsistent or untraceable threats, explains control placement and residual risk, and submits the validated model.
