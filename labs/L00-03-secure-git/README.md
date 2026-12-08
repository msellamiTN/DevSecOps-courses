# L00-03 — Signed Git and Secret-Scanning Hooks

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** VALIDATED — GitHub-hosted Ubuntu 24.04 + WS-WIN11-HYPERV-VAGRANT (4/4) · Foundation · 90 minutes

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

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant C as git commit
    participant H as pre-commit hook
    participant GL as gitleaks
    participant K as GPG
    Dev->>C: git commit -m "..."
    C->>H: staged diff
    H->>GL: protect --staged
    alt secret found
        GL-->>Dev: BLOCK — names the leak
    else clean
        GL-->>C: no leaks
        C->>K: sign commit (KEYID)
        K-->>Dev: signed commit accepted
    end
```
Commit signing binds authorship to a private key — anyone can set `user.name`; only the keyholder can produce a valid signature. GitHub marks such commits "Verified". gitleaks scans diffs/files against secret patterns; a **pre-commit** hook stops the secret before history records it — after push it's already public (revocation required, deletion insufficient).

> **Deck variant (lab 00.2):** the deck's "Git sécurisé" (1,5 h) — signed repo, gitleaks hook, `git rm --cached` recovery. Same lab; evidence names differ.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Install the gitleaks pre-commit hook

- **Target file:** `labs/L00-03-secure-git/practice/pre-commit-config.yaml`

```bash
R="$(git rev-parse --show-toplevel)"   # anchor: works from any directory inside the repo
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L00-03 2>/dev/null || git switch practice/L00-03   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
cd "$R/labs/L00-03-secure-git" && mkdir -p practice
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


Create `practice/pre-commit-config.yaml` — copy this code:

```yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.24.3
    hooks:
      - id: gitleaks
```

```bash
code practice/pre-commit-config.yaml   # VS Code: paste → Ctrl+S (or: nano practice/pre-commit-config.yaml)
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp starter/pre-commit-config.yaml practice/pre-commit-config.yaml
# With the pre-commit framework installed:
#   pre-commit install --config practice/pre-commit-config.yaml
```

</details>

Then install the equivalent manual hook in the repo — `code` this file:

```bash
code "$R/.git/hooks/pre-commit"   # VS Code: paste → Ctrl+S (or: nano "$R/.git/hooks/pre-commit")
```

```bash
#!/usr/bin/env bash
exec gitleaks protect --staged -v
```

```bash
chmod +x "$R/.git/hooks/pre-commit"
```

If `gitleaks` is not yet on your PATH (`command -v gitleaks`), install it first — inside the `devsec` Vagrant guest use `~/formation/scripts/installer.sh gitsec`; on plain Ubuntu `sudo apt install gitleaks` also works.

### Task 2 — Configure commit signing and verify one commit

- **Target file:** `practice/signing-evidence.txt`

```bash
# 1) Disposable lab keypair (no passphrase — lab only)
gpg --batch --gen-key <<'EOF'
Key-Type: EDDSA
Key-Curve: ed25519
Name-Real: Lab Learner
Name-Email: learner@example.com
Expire-Date: 0
%no-protection
EOF

# 2) Extract the key ID — do NOT paste a literal <KEYID>
KEYID=$(gpg --list-secret-keys --keyid-format LONG | awk '/^sec/{split($2,a,"/"); print a[2]}')
echo "KEYID=$KEYID"          # expect a 16-hex-char ID like 9FD238FA2F91ABDF

# 3) Point Git at the key and enable signing
git config user.name "Lab Learner"
git config user.email "learner@example.com"
git config user.signingkey "$KEYID"
git config commit.gpgsign true

# 4) Signed commit + evidence (must show "Good signature")
git commit --allow-empty -m "test: signed commit"
{ git config --list | grep -i sign; git log --show-signature -1; } \
  | tee "$(git rev-parse --show-toplevel)/labs/L00-03-secure-git/practice/signing-evidence.txt"
```

Expected: `git log --show-signature -1` prints `gpg: Signature made ...` + `gpg: Good signature from "Lab Learner <learner@example.com>"`. If it shows the commit with **no** `gpg:` lines, the commit is unsigned — the config wasn't set; fix step 3 then re-commit with `git commit --amend -S --no-edit`.

<details>
<summary>SSH signing alternative</summary>

If GPG is awkward, Git 2.34+ signs with SSH keys: `git config gpg.format ssh`, `git config user.signingkey ~/.ssh/id_ed25519.pub`, `commit.gpgsign true`. `git log --show-signature` then shows "Good SSH signature".

</details>

### Task 3 — Scan the planted-secret fixture and capture detection

- **Target file:** `practice/gitleaks-report.txt`

```bash
R="$(git rev-parse --show-toplevel)"
gitleaks detect --source "$R/labs/L00-03-secure-git/fixtures/planted-secret" --no-git \
  --config "$R/labs/L00-03-secure-git/starter/.gitleaks.toml" --redact -v \
  2>&1 | tee "$R/labs/L00-03-secure-git/practice/gitleaks-report.txt"
# Docker alternative:
# docker run --rm -v "$R:/repo" zricethezav/gitleaks:latest detect --source /repo/labs/L00-03-secure-git/fixtures/planted-secret --no-git --config /repo/labs/L00-03-secure-git/starter/.gitleaks.toml --redact -v
```

Expect the report to name `AKIAIOSFODNN7EXAMPLE` (or the `D2AI-TRAINING-SECRET` token) in `app.config`.

### Task 4 — Remediate and prove the rescan is clean

- **Target file:** `practice/gitleaks-clean.txt`

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L00-03-secure-git/fixtures/planted-secret/app.config" /tmp/app.config
sed -i '/api_key/d; /aws_access_key_id/d' /tmp/app.config
gitleaks detect --source /tmp/app.config --no-git \
  --config "$R/labs/L00-03-secure-git/starter/.gitleaks.toml" --redact -v \
  2>&1 | tee "$R/labs/L00-03-secure-git/practice/gitleaks-clean.txt"
```

<details open>
<summary>`gitleaks dir` vs `detect`</summary>

`gitleaks dir` only exists in gitleaks >= 8.18; the Ubuntu package (8.16) and older releases accept `detect --source <path> --no-git` for both files and directories — that form is used here so it works on every version.

</details>

## 9. VALIDATE — Automated Self-Check
```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L00-03-secure-git/validation/verify.py" --target "$R/labs/L00-03-secure-git/practice" \
  | tee "$R/labs/L00-03-secure-git/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 4/4 PASS` **once Tasks 1–4 are complete**. `[FAIL]` lines mid-lab mean an evidence file is missing or its content doesn't match — re-run the task whose file is named.

**Knowledge check** before running:
1. Why is deleting a leaked line and recommitting *not* remediation?
2. What does a client-side hook fail to protect against?

## 10. BREAK — Controlled Failure

**Step 1 — Create a scratch repo and install the manual hook** (works with or without the `pre-commit` framework):

```bash
R="$(git rev-parse --show-toplevel)"
mkdir -p /tmp/leaky && cd /tmp/leaky && git init -q
printf '#!/usr/bin/env bash\nexec gitleaks protect --staged -v\n' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

**Step 2 — Plant the secret and try to commit:**

```bash
cp "$R/labs/L00-03-secure-git/fixtures/planted-secret/app.config" .
git add app.config && git commit -m "add config"; echo "exit=$?"
cd "$R"
```

Expected: `exit=1` — the commit is **rejected** with a gitleaks finding naming `AKIAIOSFODNN7EXAMPLE` — a client-side control firing before history records the secret. If you have the `pre-commit` framework you may instead run `pre-commit install` in the scratch repo; the manual hook above is the dependency-free equivalent.

## 11. FIX — Diagnosis and Remediation

**Step 1 — If the secret reached the index/history, unstage and scrub it:**

```bash
cd /tmp/leaky
git rm --cached app.config
rm -f app.config
git status --short    # working tree clean, app.config untracked-removed
cd "$(git rev-parse --show-toplevel)"
```

(For a real repository where the secret was already committed or pushed: rotate it at the source first, then rewrite history — `git rm --cached` alone does not purge history.)

**Step 2 — Verify clean with a gitleaks run** — the same command as Task 4:

```bash
gitleaks detect --source /tmp/leaky --config "$(git rev-parse --show-toplevel)/labs/L00-03-secure-git/starter/.gitleaks.toml" --redact -v
```

Expected: `no leaks found`.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why is signature verification an attribution control rather than an integrity control? Why does pre-commit gitleaks *reduce* but not *eliminate* secret-leak risk?

## 13. CHALLENGE — Independent Engineering
Add the CI counterpart: a `gitleaks` step in `.github/workflows/` that fails on any finding — the server-side backstop for hooks that weren't installed.

## 14. SOLUTION — Reference Implementation
`solution/` shows the four evidence files' expected shape (markers the grader looks for). Your key material and scan output will differ — that's fine.

## 15. CLEANUP
```bash
gpg --delete-secret-and-public-key "$(gpg --list-secret-keys --keyid-format LONG | awk '/^sec/{split($2,a,"/"); print a[2]}')"   # disposable lab keypair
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

**Recorded run — 2026-12-08 (M2I-VM verbatim): PASS — grader 4/4 on commit `d1555c5`.** M2i Guacamole guest `devsec`, `practice/L00-03` branch. README commands run verbatim: config copied, manual hook `exec gitleaks protect --staged -v` installed+exec'd, KEYID `9FD238FA2F91ABDF` extracted, `user.signingkey`/`commit.gpgsign` set, signed empty commit `d6445e4`, evidence teed, `detect --no-git` found both planted secrets (`data2ai-training-secret`, `aws-access-token` AKIAIOSFODNN7EXAMPLE) in `app.config`, sed-scrubbed rescan `no leaks found`. BREAK verified: `/tmp/leaky` scratch repo + hook → commit **rejected**, finding naming `AKIAIOSFODNN7EXAMPLE`.

**Recorded run — 2026-12-07 (WS-WIN11-HYPERV-VAGRANT): PASS — grader 4/4 PASS on commit `3c1a7ae`.** M2i formateur host, Windows + Hyper-V + Vagrant 2.4.9, `boxen/ubuntu-24.04` guest `devsec` (4 vCPU/8 GB). Full learner path in-guest: `apt install gitleaks` (8.16), ed25519 keypair generated, KEYID extracted via `gpg --list-secret-keys`, signed commit verified (`Good signature`), gitleaks detected planted `AKIAIOSFODNN7EXAMPLE`, scrubbed rescan `no leaks found`. First-run defects found+fixed: `<KEYID>` placeholder → real extraction command; `gitleaks dir` → `detect --no-git` (8.16 compat); cwd anchoring. Substitutes for WSL2 profile per `docs/real-environment-validation.md` G3.

## Definition of Done
Signed commit verified; gitleaks hook installed; planted secret caught on scan; clean rescan proven; grader 4/4.
