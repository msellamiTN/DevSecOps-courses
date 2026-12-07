# Learning Assessment Plan (LAP)

## 1. Assessment purpose

Assess observable engineering competence rather than memorization or command completion.

## 2. Proposed weighting

| Component | Weight | Evidence |
|---|---:|---|
| Guided and independent labs | 40% | Validated lab submissions and evidence |
| Knowledge checks | 15% | Module quizzes with explanations |
| Integrated capstone | 35% | Secure pipeline, reports, artifact verification and deployment evidence |
| Technical defense | 10% | Learner explains architecture, findings, decisions and residual risk |
| **Total** | **100%** | |

Weights are proposed and must be calibrated during the pilot.

## 3. Passing criteria

- Overall score: at least 70/100.
- Capstone: at least 60% of capstone points.
- Mandatory controls: secrets are not committed; testing targets are authorized and isolated; artifact verification is demonstrated.
- Any critical safety or credential-handling violation requires remediation before successful completion.

## 4. Capstone rubric

| Dimension | Points |
|---|---:|
| Threat model and architecture rationale | 10 |
| Secrets handling | 10 |
| SAST and dependency analysis | 10 |
| Container/IaC scanning and remediation | 10 |
| DAST and retest evidence | 10 |
| SBOM quality and interpretation | 10 |
| Artifact signing and verification | 10 |
| CI/CD policy gates and failure behavior | 15 |
| Evidence quality, reproducibility and cleanup | 10 |
| Technical defense and residual-risk analysis | 5 |
| **Total** | **100** |

## 5. Lab-specific observable criteria

| Lab | Assessed behavior | Minimum evidence |
|---|---|---|
| L00-02 Threat Modeling | STRIDE classification, asset/boundary references, mitigation ownership and risk-score consistency | Valid model accepted; incomplete or inconsistent model rejected |
| L04-04 Kubernetes Admission | CRD/CEL type checking, receiver-only Deployment writes, digest pinning, fencing monotonicity and scale denial | Real Kubernetes API allow/deny results and RBAC checks on GitHub-hosted Kind |
| L05-01 Secure Pipeline | Least-privilege permissions, SHA-pinned actions, secret handling and trusted OIDC job boundary | Compliant workflow accepted; deliberately insecure workflow rejected |
| L05-02 Capstone Evidence Gate | Evidence hashes, source/provenance binding, signature identity, promotion fencing and exact deployed/tested digest | Complete synthetic evidence pack accepted; tampered, incomplete or mismatched pack rejected |

## 6. Runtime validation environment

Automated practical evidence is collected on disposable GitHub-hosted Actions VMs. Each assessment record must include the runner label, OS image, architecture, full commit SHA, workflow URL, tool versions and sanitized artifact reference. A learner may reproduce the work locally, but no learner-owned VM or self-hosted runner is required for course validation.

## 7. Evidence integrity

Evidence must identify the lab, environment, tool version, command or workflow, timestamp where relevant, result and learner interpretation. Secrets, tokens, private keys and personal data must be redacted.

## 8. Feedback and remediation

Learners receive rubric-linked feedback. A failed criterion must include the missing evidence and a specific remediation task. Reassessment should test the competency in a changed context, not simply repeat the same command.
