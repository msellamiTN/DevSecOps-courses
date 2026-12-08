# L06-01 — Gates for Agent-Generated Code

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (grader verified locally; VM not run) · Advanced · 2 hours

## 1. Business Scenario
SecureBank now lets a coding agent open PRs. Review bandwidth doesn't scale with a machine that never sleeps — so agent PRs get *stricter* treatment than human ones: a mandatory label, every scan enforced, a required human reviewer, and a token that can't touch `main`. Agent code has no free pass.

> **Release project — Phase 5/5 extension (AI).** The hardened pipeline (L05-01) now faces a new author class. **In:** an agent that opens PRs. **Out:** `agent-pr.yml` + `CODEOWNERS` — the gate policy that makes agent PRs safe to merge. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Build a PR workflow that triggers only for `agent-generated` PRs, forces SAST+secrets+SCA, keeps permissions least-privilege, and requires human sign-off via CODEOWNERS.

> **You will produce:** `practice/agent-pr.yml` (gated workflow), `practice/CODEOWNERS` (human reviewer rule).

> **Depends on:** L05-01 (pipeline trust). Feeds: the risk-tiered-autonomy model formalized in L06-03.

## 3. Learning Objectives
- Gate CI on the `agent-generated` label so agent PRs alone pay the stricter toll.
- Enforce the full scan battery (Semgrep, gitleaks, pip-audit) on generated code.
- Constrain the workflow token (`permissions:`) — write scopes live on branches, never main.
- Require human approval through CODEOWNERS as the merge-blocker.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Agent[Agent opens PR<br/>label: agent-generated] --> WF[agent-pr.yml:<br/>label-gated job]
  WF --> S1[semgrep --error]
  WF --> S2[gitleaks --exit-code]
  WF --> S3[pip-audit --fail-level]
  S1 & S2 & S3 --> Green{scans green?}
  Green -->|yes| CO[CODEOWNERS:<br/>human review required]
  Green -->|no| Block[merge BLOCKED]
  CO --> Merge[merge allowed]
```
The label is the trust signal; the scans handle the code risk; CODEOWNERS handles the accountability gap — who approved machine-written code.

## 5. Prerequisites
Understanding of GitHub Actions (L05-01). No cluster — this lab is pure YAML/artifact work; the grader validates structure.

## 6. Starter Environment
- `starter/agent-pr.yml`: triggers on all PRs, no scans, no permissions block.
- `starter/CODEOWNERS`: comment-only.
- `solution/`: gated workflow + owner rule.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant A as Agent
    participant PR as PR + label agent-generated
    participant W as Workflow gates
    participant H as Human (CODEOWNERS)
    A->>PR: open PR with changes
    PR->>W: if label agent-generated → gates run
    W-->>PR: checks reported
    PR->>H: CODEOWNERS requires human review
    alt approved
        H-->>PR: merge allowed
    else not approved
        H-->>PR: blocked — no agent self-merge
    end
```
Generated code fails differently than human code: more volume, subtler flaws, plausible-but-wrong output. The control model inverts "trust then verify" into "verify always" — every agent PR carries a provenance label, runs the whole battery, and waits for a named human. `pull_request` (not `pull_request_target`) matters even more here: agent-authored workflows must never get repo-token privileges on untrusted code.

> **Deck variant (lab 06.1):** the deck's agent-PR gate — label + scans + human CODEOWNER + branch-scoped token. `gh pr checks 42` is the reviewer's verification view.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Trigger on pull_request

- **Target file:** `practice/agent-pr.yml`

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L06-01 2>/dev/null || git switch practice/L06-01   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice"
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


Create `practice/agent-pr.yml` — copy this code:

```yaml
name: agent-pr
on:
  pull_request:

jobs:
  agent-gates:
    runs-on: ubuntu-latest
    steps:
      - run: echo "todo"
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/agent-pr.yml"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/agent-pr.yml")
```

Create `practice/CODEOWNERS` — copy this code:

```text
# Require a human review on every PR — complete the owner rule.
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/CODEOWNERS"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/CODEOWNERS")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made files instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/starter/agent-pr.yml" "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/agent-pr.yml"
cp "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/starter/CODEOWNERS" "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/CODEOWNERS"
```

</details>

### Task 2 — Gate on the `agent-generated` label

- **Target file:** `practice/agent-pr.yml`

Add the job condition: `if: contains(github.event.pull_request.labels.*.name, 'agent-generated')`.

<details>
<summary>Why a label gate?</summary>

Human PRs shouldn't pay for scans designed for machine output; unlabeled PRs shouldn't silently skip them either — the bot must label its own PRs (or a triage step does).

</details>

### Task 3 — Enforce all three scans

- **Target file:** `practice/agent-pr.yml`

Steps: `semgrep --config rules/ --error`, `gitleaks git --exit-code 1`, `pip-audit --requirement requirements.txt --fail-level high`. Each must be able to fail the job.

### Task 4 — Declare least-privilege `permissions:`

- **Target file:** `practice/agent-pr.yml`

`permissions: contents: read` at workflow level. Write permissions (comments, PR updates) go on the specific step/job that needs them — on the agent's *branch*, never main.

### Task 5 — Require a human in CODEOWNERS

- **Target file:** `practice/CODEOWNERS`

Add an owner rule, e.g. `* @d2-secu` — with branch protection "require review from code owners" this becomes a merge-blocker.

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/validation/verify.py" --target practice | tee "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why `pull_request` and never `pull_request_target` for agent code?
2. What does CODEOWNERS add that required-reviewer settings alone don't?

## 10. BREAK — Controlled Failure
**Step 1 — Back up the workflow, then remove the label gate** (the workflow now applies to every PR — or none):

```bash
cp "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/agent-pr.yml" /tmp/agent-pr.yml.bak
sed -i "/agent-generated/d" "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/agent-pr.yml"
```

**Step 2 — Run the grader — Task 2 must fail:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/validation/verify.py" --target practice
```

Expected: `[FAIL] Task 2`.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the `if:` line from the backup:**

```bash
cp /tmp/agent-pr.yml.bak "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/agent-pr.yml"
```

**Step 2 — Re-run and confirm 5/5:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/validation/verify.py" --target practice
```

Expected: `LAB SCORE: 5/5 PASS`. Optional second break: delete one scan step — Task 3 fails; the gate is only as strong as its weakest removal.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why are agent PRs *stricter* rather than trusted-equally? Which of the four controls is the accountability control vs the correctness controls?

## 13. CHALLENGE — Independent Engineering
Add a `gh pr checks`-style bot comment step that posts the scan summary onto the PR, so the human reviewer sees evidence without opening CI logs.

## 14. SOLUTION — Reference Implementation
`solution/agent-pr.yml` + `solution/CODEOWNERS` show one compliant gate — step ordering and action pins may differ.

## 15. CLEANUP
Nothing running — YAML artifacts only.

## 16. Evidence Checklist
- [ ] `practice/agent-pr.yml` — label gate, 3 scans, permissions block
- [ ] `practice/CODEOWNERS` — human owner rule
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *Job skipped on real PRs*: the label must exist on the PR — agents or a labeler workflow must set `agent-generated`.
- *`labels.*.name` syntax*: it's `github.event.pull_request.labels.*.name` inside `contains(...)`.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/5), `solution/` passes 5/5, `starter/` fails (1/5). VM run: **NOT RUN** — artifact-shape lab.

## Definition of Done
Label-gated workflow; all three scans; least-privilege permissions; CODEOWNERS human reviewer; grader 5/5.
