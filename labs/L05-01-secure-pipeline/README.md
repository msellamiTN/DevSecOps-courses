# L05-01 — Secure CI/CD Pipeline Baseline

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Practitioner · **Duration:** 90–120 minutes (to be measured)

## 1. Business Scenario

SecureBank has a GitHub Actions pipeline that builds and tests a transaction API. The existing workflow has excessive token permissions, mutable action references and unsafe secret handling. Your task is to establish a verifiable pipeline security baseline before adding application-specific security gates.

> **Release project — Phase 5/5 — Secure pipeline & release.** Every control exists — but the pipeline running them is itself attack surface (`pull_request_target` + write-all + mutable actions + secrets in `run:`). Remediate the workflow; prove the validator rejects each weakened variant. **In:** unsafe starter workflow. **Out:** `secure-pipeline.yml` + policy reports. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Review the starter workflow, run the policy validator, remediate every violation and demonstrate that the validator rejects deliberately weakened variants.

> **You will produce:** `practice/secure-pipeline.yml` (compliant workflow), `practice/validation-evidence.txt`, plus before/after `workflow_policy.py` JSON reports.

> **Depends on:** none directly; the policy it enforces wraps every module's checks. Feeds: this workflow is the CI contract the L05-02 capstone references.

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

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant PR as Pull Request
    participant W as Workflow
    participant P as workflow_policy.py
    participant S as Secrets
    PR->>W: trigger (pull_request)
    W->>P: permissions write-all? secrets echoed?
    alt insecure
        P-->>PR: findings — least-privilege violated
        PR->>W: fix: job permissions + masked secrets
        W->>P: recheck → clean
    else secure
        P-->>PR: policy PASS
    end
```

Review the workflow permissions model, event trust, action supply-chain risk, secret contexts, environment protection and OIDC trust conditions. A job that only builds source should not receive package-write or deployment permissions.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Copy starter workflow to `practice/` and run baseline scan

- **Working directory:** repository root
- **Target file:** `labs/L05-01-secure-pipeline/practice/secure-pipeline.yml` (create from `starter/insecure-pipeline.yml`)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L05-01 2>/dev/null || git switch practice/L05-01   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice"
```

<details>
<summary>Watch the stack — Portainer web UI (optional)</summary>

```bash
# module-01-vault ships Portainer; any other lab uses start-or-create:
docker start data2ai-portainer 2>/dev/null || docker run -d --name data2ai-portainer --restart unless-stopped \
  -p 9000:9000 -p 9443:9443 -v /var/run/docker.sock:/var/run/docker.sock:ro -v portainer-data:/data \
  portainer/portainer-ce:lts --http-enabled
  docker logs data2ai-portainer 2>&1 | grep setup_token   # required at first login
  hostname -I | cut -d" " -f1   # VM IP for host-browser access
```

Open `https://localhost:9443` inside the VM or `https://<vm-ip>:9443` from the host (IP shown above; self-signed — accept the warning). Live `localhost` alternative: `vagrant ssh devsec -- -L 9443:localhost:9443`. At first login, paste the `setup_token` printed above, then create the admin password. Every lab container is under **Home -> local**.

</details>

> **First login?** Get the setup token: `docker logs data2ai-portainer 2>&1 | grep setup_token`


Create `practice/secure-pipeline.yml` — copy this code (intentionally insecure — you fix it task by task):

```yaml
name: insecure-training-pipeline

on:
  pull_request_target:
  push:
    branches: [main]

permissions: write-all

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Print deployment token
        run: echo "${{ secrets.DEPLOY_TOKEN }}"
      - name: Build
        run: echo "training build"
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/starter/insecure-pipeline.yml" "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml"
```

</details>

```bash
python3 scripts/module-05/workflow_policy.py \
  --workflow "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml" \
  --policy "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/policy/workflow-security-policy.json" || true
```

### Task 2 — Remediate triggers, permissions, action pinning, and secrets

- **Target file:** `labs/L05-01-secure-pipeline/practice/secure-pipeline.yml` (edit)
- **Goal:**
  1. Replace `pull_request_target` with `pull_request` (or separate untrusted PR validation from protected release jobs).
  2. Replace `permissions: write-all` with explicit least-privilege permissions (`contents: read`).
  3. Pin every `uses:` external action to a full 40-char commit SHA and set `with: persist-credentials: false` on `actions/checkout`.
  4. Remove `${{ secrets.* }}` interpolation inside `run:` shell commands.

<details>
<summary>Hint — Checking OIDC job boundaries</summary>

If a job uses `id-token: write` or `attestations: write`, `workflow_policy.py` requires a trusted-ref `if:` guard or a push-only workflow.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why is `pull_request_target` dangerous even when the job has no secrets — what identity does it grant the fork's code?
2. `actions/checkout@<SHA>` is pinned — why does `persist-credentials: false` still matter?

Run the local grader against `practice/secure-pipeline.yml` (do not copy `fixtures/secure-pipeline.yml` until you pass):

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — workflow_policy.py passes on practice/secure-pipeline.yml
LAB SCORE: 1/1 PASS
```

Academy Quality also runs this policy over every workflow under `.github/workflows/`.

## 10. BREAK — Controlled Failure

**Step 1 — Copy your pipeline to a disposable file:**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml" /tmp/weakened.yml
```

**Step 2 — Introduce ONE violation (run one option at a time, revert between tries):**

```bash
# Option 1 — mutable tag:
sed -i 's#actions/checkout@[0-9a-f]\{40\}#actions/checkout@v4#' /tmp/weakened.yml
# Option 2 — write-all token:
sed -i 's/^permissions:/permissions: write-all\n# disabled:/' /tmp/weakened.yml
# Option 3 — privileged PR trigger:
sed -i 's/^  pull_request:/  pull_request_target:/' /tmp/weakened.yml

python3 "$(git rev-parse --show-toplevel)/scripts/module-05/workflow_policy.py --workflow /tmp/weakened.yml \
  --policy "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/policy/workflow-security-policy.json"; echo "exit=$?"
```

Expected: `status: FAIL` with a specific `code` (ACTION-001, PERM-002, TRIGGER-001, or SECRET-001). Revert and try the next option — one break at a time.

## 11. FIX — Diagnosis

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

**Step 1 — Re-run the validator on your untouched `practice/` file** (the breaks lived in `/tmp` — nothing to restore):

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-05/workflow_policy.py --workflow "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml" \
  --policy "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/policy/workflow-security-policy.json"
```

Expected: `status: PASS`.

**Step 2 — Write up the diagnosis:** fix the trust boundary, not just the reported line. Explain which actor controls the workflow input and what token/secret it can access.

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
### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 1/1 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L05-01/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

The learner submits a compliant workflow, a passing policy report, a rejected insecure variant, regression tests and a concise trust-boundary explanation.
