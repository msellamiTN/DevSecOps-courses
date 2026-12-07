# L00-03 — Signed Git and Secret-Scanning Hooks

> **Status:** BUILDING (grader verified locally; VM not run) · Foundation · 90 minutes

## 1. Business Scenario
Before any SecureBank code changes hands, the repo itself must be trustworthy: commits cryptographically attributable to their author, and an automated gate that stops secrets from ever entering history. A leaked key in `git log` is an incident; an unsigned commit is an attribution gap.

> **Release project — Phase 0/5 — Foundations.** Workstation verified (L00-01); now secure the repo where all later evidence lands. **In:** a working Git install. **Out:** signed commits + an active gitleaks pre-commit hook + scan evidence — the hygiene baseline every later commit relies on. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Enable commit signing on a working repo, prove a signed commit verifies, install a gitleaks hook, and prove it catches a planted secret — then prove the tree is clean after remediation.

> **You will produce:** `practice/signing-evidence.txt` (config + verified commit), `practice/pre-commit-config.yaml` (gitleaks hook), `practice/gitleaks-report.txt` (detection), `practice/gitleaks-clean.txt` (clean rescan).

> **Depends on:** L00-01 (workstation). Feeds: every artifact committed later in the course rides on this hygiene.

## 3. Learning Objectives
- Configure Git commit signing (SSH or GPG) and verify a signature.
- Install a pre-commit gitleaks hook and understand what it intercepts.
- Run gitleaks against a tree with a planted secret and read its report.
- Remediate a leak correctly: rotate/remove the secret, not just delete the line and recommit carelessly.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Dev[Learner commits] --> Hook[pre-commit hook:<br/>gitleaks]
  Hook -->|secret found| Block[Commit BLOCKED]
  Hook -->|clean| Sign[GPG/SSH signature]
  Sign --> Repo[(Signed history:<br/>attributable commits)]
  Leak[fixtures/planted-secret] --> Scan[gitleaks detect]
  Scan --> Report[gitleaks-report.txt]
```
The hook is a *client-side* control — it protects the repo only if installed; server-side scanning (GitHub push protection, CI gitleaks job) is the complementary layer covered in module 05.

## 5. Prerequisites
Git 2.34+, `gpg` (ships with Git Bash and Ubuntu) or an SSH key for SSH signing, `gitleaks` CLI **or** Docker to run `zricethezav/gitleaks`, Python 3.12+ for the grader. WSL2 users: run everything inside your WSL distro.

## 6. Starter Environment
- `fixtures/planted-secret/app.config`: contains a training-only fake secret (`D2AI-TRAINING-SECRET-…`, `AKIAIOSFODNN7EXAMPLE` — AWS's documented example key, not real).
- `starter/pre-commit-config.yaml`: pinned pre-commit gitleaks hook config.
- `starter/.gitleaks.toml`: default Gitleaks rules plus a deterministic rule for the synthetic `D2AI-TRAINING-SECRET-<12 chars>` fixture token.
- `solution/`: example evidence files showing expected shape.

## 7. LEARN — Context
Commit signing binds authorship to a private key — anyone can set `user.name`; only the keyholder can produce a valid signature. GitHub marks such commits "Verified". gitleaks scans diffs/files against secret patterns; a **pre-commit** hook stops the secret before history records it — after push it's already public (revocation required, deletion insufficient).

> **Deck variant (lab 00.2):** the deck's "Git sécurisé" (1,5 h) — signed repo, gitleaks hook, `git rm --cached` recovery. Same lab; evidence names differ.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Install the gitleaks pre-commit hook

- **Target file:** `labs/L00-03-secure-git/practice/pre-commit-config.yaml`

```bash
git checkout -b practice/L00-03
cp labs/L00-03-secure-git/starter/pre-commit-config.yaml labs/L00-03-secure-git/practice/pre-commit-config.yaml
# If you have pre-commit installed:  pre-commit install --config labs/L00-03-secure-git/starter/pre-commit-config.yaml
# Equivalent manual hook also acceptable: .git/hooks/pre-commit calling `gitleaks protect --staged`
```

### Task 2 — Configure commit signing and verify one commit

- **Target file:** `practice/signing-evidence.txt`

```bash
gpg --batch --gen-key <<'EOF'
Key-Type: EDDSA
Key-Curve: ed25519
Name-Real: Lab Learner
Name-Email: learner@example.com
Expire-Date: 0
%no-protection
EOF
git config user.signingkey <KEYID>; git config commit.gpgsign true
git commit --allow-empty -m "test: signed commit"
{ git config --list | grep -i sign; git log --show-signature -1; } \
  | tee labs/L00-03-secure-git/practice/signing-evidence.txt
```

??? tip "SSH signing alternative"
    If GPG is awkward, Git 2.34+ signs with SSH keys: `git config gpg.format ssh`, `git config user.signingkey ~/.ssh/id_ed25519.pub`, `commit.gpgsign true`. `git log --show-signature` then shows "Good SSH signature".

### Task 3 — Scan the planted-secret fixture and capture detection

- **Target file:** `practice/gitleaks-report.txt`

```bash
gitleaks dir --config labs/L00-03-secure-git/starter/.gitleaks.toml --redact \
  labs/L00-03-secure-git/fixtures/planted-secret \
  2>&1 | tee labs/L00-03-secure-git/practice/gitleaks-report.txt
# Docker alternative:
# Docker alternative: mount the repo and pass --config /repo/labs/L00-03-secure-git/starter/.gitleaks.toml
```

Expect the report to name `AKIAIOSFODNN7EXAMPLE` (or the `D2AI-TRAINING-SECRET` token) in `app.config`.

### Task 4 — Remediate and prove the rescan is clean

- **Target file:** `practice/gitleaks-clean.txt`

```bash
cp labs/L00-03-secure-git/fixtures/planted-secret/app.config /tmp/app.config
sed -i '/api_key/d; /aws_access_key_id/d' /tmp/app.config
gitleaks dir --config labs/L00-03-secure-git/starter/.gitleaks.toml --redact /tmp \
  2>&1 | tee labs/L00-03-secure-git/practice/gitleaks-clean.txt
```

## 9. VALIDATE — Automated Self-Check
```bash
python3 labs/L00-03-secure-git/validation/verify.py --target practice | tee labs/L00-03-secure-git/practice/validation-evidence.txt
```
Expect `LAB SCORE: 4/4 PASS`.

**Knowledge check** before running:
1. Why is deleting a leaked line and recommitting *not* remediation?
2. What does a client-side hook fail to protect against?

## 10. BREAK — Controlled Failure
```bash
# Try committing the planted secret into a scratch repo with the hook active:
mkdir -p /tmp/leaky && cd /tmp/leaky && git init -q && pre-commit install
cp "$OLDPWD/labs/L00-03-secure-git/fixtures/planted-secret/app.config" .
git add app.config && git commit -m "add config"   # expect: hook BLOCKS the commit
cd "$OLDPWD"
```

## 11. FIX — Diagnosis and Remediation
If a secret did reach history: rotate it at the source first, then scrub (`git rm --cached` + history rewrite for local-only). Verify with a clean gitleaks run — this lab's Task 4 evidence.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why is signature verification an attribution control rather than an integrity control? Why does pre-commit gitleaks *reduce* but not *eliminate* secret-leak risk?

## 13. CHALLENGE — Independent Engineering
Add the CI counterpart: a `gitleaks` step in `.github/workflows/` that fails on any finding — the server-side backstop for hooks that weren't installed.

## 14. SOLUTION — Reference Implementation
`solution/` shows the four evidence files' expected shape (markers the grader looks for). Your key material and scan output will differ — that's fine.

## 15. CLEANUP
```bash
gpg --delete-secret-and-public-key <KEYID>   # disposable lab keypair
rm -rf /tmp/leaky /tmp/app.config
```

## 16. Evidence Checklist
- [ ] `practice/pre-commit-config.yaml` — gitleaks hook
- [ ] `practice/signing-evidence.txt` — signing config + `Good signature`/SSH equivalent
- [ ] `practice/gitleaks-report.txt` — planted secret detected
- [ ] `practice/gitleaks-clean.txt` — `no leaks found` after remediation

## 17. Troubleshooting
- *gpg gen-key hangs*: use the `%no-protection` batch recipe shown; on headless hosts add `%echo done`.
- *gitleaks absent*: `go install …/gitleaks@latest`, download the release binary, or use the Docker image shown.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/4), `solution/` passes 4/4. VM run: **NOT RUN** — requires gpg/gitleaks on the learner workstation.

## Definition of Done
Signed commit verified; gitleaks hook installed; planted secret caught on scan; clean rescan proven; grader 4/4.
