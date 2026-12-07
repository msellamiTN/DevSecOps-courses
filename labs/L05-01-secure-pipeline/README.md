> **Status:** BUILDING (CI passed; VM not run) · **Level:** Practitioner · **Duration:** 90–120 minutes (to be measured)

> **Status:** BUILDING · **Level:** Practitioner · **Duration:** 90–120 minutes (to be measured)

## 1. Business Scenario

SecureBank has a GitHub Actions pipeline that builds and tests a transaction API. The existing workflow has excessive token permissions, mutable action references and unsafe secret handling. Your task is to establish a verifiable pipeline security baseline before adding application-specific security gates.

## 2. Mission

Review the starter workflow, run the policy validator, remediate every violation and demonstrate that the validator rejects deliberately weakened variants.

## 3. Learning Objectives

- Scope GitHub Actions token permissions to the minimum required.
- Explain the risks of mutable action tags and privileged pull-request triggers.
- Separate untrusted pull-request validation from trusted release operations.
- Handle secrets through narrowly scoped environment variables and short-lived identity.
- Produce machine-readable policy results.

## 4. Trust boundaries

```mermaid
flowchart LR
  PR[Untrusted pull request] --> CI[Read-only validation job]
  CI --> Test[Tests and security checks]
  Main[Protected branch] --> Release[Trusted release job]
  Release --> OIDC[Short-lived OIDC identity]
  OIDC --> Registry[Artifact registry]
  Registry --> Verify[Digest and provenance verification]
```

Forked pull requests are untrusted input. They must not receive deployment credentials, write permissions or access to protected environments.

## 5. Prerequisites

- Git and GitHub Actions fundamentals.
- Python 3.12.
- PyYAML (provided by the Academy documentation/test dependencies).
- Repository checkout.

## 6. Starter Environment

- `starter/insecure-pipeline.yml` — deliberately unsafe training workflow.
- `fixtures/secure-pipeline.yml` — compliant reference fixture for validator tests.
- `policy/workflow-security-policy.json` — machine-readable policy.
- `scripts/module-05/workflow_policy.py` — validator.

## 7. LEARN — Security controls

Review the workflow permissions model, event trust, action supply-chain risk, secret contexts, environment protection and OIDC trust conditions. A job that only builds source should not receive package-write or deployment permissions.

## 8. BUILD — Implementation

1. Inspect the insecure starter workflow.
2. Run the validator and classify each finding.
3. Create a corrected workflow with explicit minimal permissions.
4. Pin external actions to full commit SHAs.
5. Set checkout credential persistence to false unless a later step explicitly requires a narrowly scoped token.
6. Keep deployment and release permissions in a separate trusted job triggered only from protected refs. The policy gate checks that OIDC/attestation write permissions have a trusted-ref guard or a push-only workflow.
7. Do not expose secrets to pull-request code.

## 9. VALIDATE — Evidence

Run:

```bash
python scripts/module-05/workflow_policy.py   --workflow labs/L05-01-secure-pipeline/starter/insecure-pipeline.yml   --policy labs/L05-01-secure-pipeline/policy/workflow-security-policy.json
```

The insecure fixture must fail with actionable findings. Run the same validator against the secure fixture; it must pass. Academy Quality also runs the policy over every workflow under `.github/workflows/`, requiring SHA-pinned external actions, checkout credential persistence disabled, explicit least privilege and trusted OIDC job boundaries. Capture the JSON report and exit status.

## 10. BREAK — Controlled Failure

Independently introduce one violation: `permissions: write-all`, a mutable action tag, `pull_request_target`, or a secret reference inside a shell command. The validator must reject it.

## 11. FIX — Diagnosis

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

Fix the trust boundary, not just the reported line. Explain which actor controls the workflow input and what token/secret it can access.

## 12. EXPLAIN — Engineering Reasoning

Explain why a SHA-pinned action still needs review and updates, why OIDC is preferable to long-lived cloud credentials, and why a protected environment is not a substitute for least-privilege workflow permissions.

## 13. CHALLENGE — Independent Engineering

Extend the policy validator to check one additional workflow risk and add positive/negative fixtures. Include a regression test and document false-positive trade-offs.

## 14. SOLUTION — Reference Implementation

The reference validator and policy are under `scripts/module-05/` and this lab's `policy/` directory. Learners should complete the challenge before reviewing the solution.

## 15. CLEANUP

No cloud resources or credentials are created. Remove temporary reports and local test workflow variants.

## 16. Evidence Checklist

- [ ] Insecure fixture rejected with findings.
- [ ] Secure fixture accepted.
- [ ] Full-SHA action references verified.
- [ ] Permissions and event trust reviewed.
- [ ] Break/Fix regression test passes.
- [ ] No secret values in logs or artifacts.

## 17. Troubleshooting

| Symptom | Evidence | Likely cause | Remediation |
|---|---|---|---|
| Workflow YAML parse error | Parser line/column | Invalid indentation or scalar | Fix YAML structure |
| Mutable action finding | `uses:` value is a tag | Action not pinned | Pin reviewed full commit SHA |
| Privilege finding | `write-all` or broad scopes | Excessive token authority | Declare minimal permissions |
| Secret-in-run finding | Secret expression in shell text | Secret exposed to command/log context | Pass only required value through scoped env and avoid echoing |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** [Run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610) validated compliant/insecure workflow fixtures, an injected mutable action reference and regression tests on Ubuntu 24.04.

**G3 — clean workstation matrix: NOT RUN.** On both WS-LINUX-2404 and WS-WIN11-WSL2 snapshots, run the workflow policy validator against the insecure starter and compliant fixture; require rejection and acceptance respectively. Inject one additional controlled policy violation and verify fail-closed rejection. Capture Python version, OS/build, exact commit, snapshot ID, JSON output, exit codes, remediation and SHA-256 evidence. No deployment credentials or real secrets are required.

The Actions result is G2 evidence only. Keep this lab BUILDING until both clean workstation profiles pass and their sanitized evidence is retained.
## Definition of Done

The learner submits a compliant workflow, a passing policy report, a rejected insecure variant, regression tests and a concise trust-boundary explanation.
