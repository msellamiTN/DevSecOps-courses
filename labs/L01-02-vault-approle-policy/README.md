# L01-02 — Configure KV v2, AppRole and Least-Privilege Policies

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Practitioner · **Target duration:** 120 minutes

## 1. Business Scenario

SecureBank has placed database and payment integration secrets in a central secrets service. The application team must receive only the database credential it needs. It must not be able to read payment integration secrets or administer Vault.

> **Release project — Phase 1/5 — Secrets at runtime.** Vault is up; now give the app a *machine identity* that can read exactly one path and nothing else. **In:** running Vault (L01-01). **Out:** KV v2 mount, least-privilege ACL, AppRole RoleID + one-use SecretID — the credential files L01-03's app consumes. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Enable KV v2, create synthetic SecureBank secrets, define a narrowly scoped ACL policy, configure an AppRole with a short-lived single-use SecretID, and prove both permitted and denied access.

> **You will produce:** `practice/policy-check.txt` (least-privilege proof), `practice/approle-check.txt` (positive + negative access evidence), `practice/validation-evidence.txt` (grader output).

## 3. Learning Objectives

- Explain KV v1 versus KV v2 API path differences.
- Read and interpret Vault ACL policy capabilities.
- Configure AppRole authentication for a machine workload.
- Distinguish RoleID, SecretID and client token.
- Apply TTL and use-count constraints to SecretID and token lifecycle.
- Prove least privilege with positive and negative tests.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart LR
  Admin[Lab administrator / root token] -->|configure| Vault[Vault]
  Vault --> KV[KV v2 secret engine]
  Vault --> Policy[app-read ACL policy]
  App[SecureBank workload identity] -->|AppRole RoleID + SecretID| Auth[AppRole auth]
  Auth -->|short-lived client token| Policy
  Policy -->|read only| DB[(securebank/db)]
  Policy -. deny .-> Pay[(securebank/payments)]
```

## 5. Prerequisites

- L01-01 environment running.
- Python 3 and OpenSSL on the host.
- Docker Compose plugin.
- No real secrets or production identities.

## 6. Starter Environment

Relevant files:
- `labs/module-01-vault/policies/app-read.hcl`
- `labs/module-01-vault/scripts/configure-approle.sh`
- `labs/module-01-vault/scripts/validate-approle.sh`

The scripts create random synthetic secret values. The AppRole SecretID is written to an ignored local directory with restrictive permissions. It is not committed.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Adm as Admin
    participant V as Vault
    participant App as Application
    participant KV as secret/data/securebank/db
    Adm->>V: policy write app-read (read only)
    Adm->>V: enable approle + create role
    App->>V: POST /v1/auth/approle/login (role_id + secret_id)
    V-->>App: token (policy app-read)
    App->>KV: GET secret (X-Vault-Token)
    alt allowed path
        KV-->>App: db credentials
    else other path
        KV-->>App: 403 denied
    end
```

KV v2 stores versioned secret data and exposes separate data and metadata API paths. An ACL policy granting read access to a KV v2 secret uses the `secret/data/...` path.

AppRole is a machine authentication method. RoleID identifies the role; SecretID acts as a credential used to authenticate. A successful login returns a Vault client token carrying the role's policies and TTL constraints.

A one-use SecretID is appropriate for this controlled demonstration, but its delivery is a security-critical step. In production, use a secure delivery or response-wrapping workflow, short TTLs, rotation and workload identity controls. Do not bake SecretIDs into images or source code.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Author your least-privilege HCL policy in `practice/`

- **Working directory:** repository root
- **Target file:** `labs/L01-02-vault-approle-policy/practice/app-read.hcl` (create)
- **Goal:** Grant `read` only to `secret/data/securebank/db` (never `secret/*`).

1. Create your practice branch and policy file:

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
   git checkout main && git pull   # sync the latest course content
   git switch -c practice/L01-02 2>/dev/null || git switch practice/L01-02   # create or reuse your branch
   git merge main --no-edit   # carry the latest fixes onto it
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice"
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


   Create `practice/app-read.hcl` — copy this code:

   ```hcl
   path "secret/data/securebank/db" {
     capabilities = ["read"]
   }
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl")
   ```

   <details>
   <summary>⚡ **Shortcut** — write the file without an editor</summary>

   ```bash
   cat > "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl" <<'EOF'
   path "secret/data/securebank/db" {
     capabilities = ["read"]
   }
   EOF
   ```

   </details>

2. Apply your policy to the running Vault container and configure AppRole:

   ```bash
   cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
   bash ./scripts/configure-approle.sh
   docker compose exec -T vault sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault policy write app-read -' \
     < "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
   ```

### Task 2 — Validate positive and negative authorization

- **Working directory:** `labs/module-01-vault`/`
- **Target file:** `labs/L01-02-vault-approle-policy/practice/validation-output.txt` (create)

1. Run the AppRole validator and capture its sanitized output:

   ```bash
   bash ./scripts/validate-approle.sh | tee "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/validation-output.txt"
   ```

   The validator creates a separate temporary SecretID for its own test, then destroys it, preserving the application's one-use SecretID for L01-03.

<details>
<summary>Hint — KV v2 policy path</summary>

KV v2 stores secret data under `secret/data/...` and metadata under `secret/metadata/...`. Writing `path "secret/securebank/db"` will be denied with `403 permission denied`.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Which KV v2 path component (`data/`) must appear in the ACL policy and why?
2. What is the difference between a *denied read* (policy) and a *missing secret* (path)?

Run the local grader from the repository root:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — app-read.hcl grants read to exact KV v2 path secret/data/securebank/db
[PASS] Task 1 — app-read.hcl avoids wildcard paths
[PASS] Task 2 — validation-output.txt records APPROLE LEAST-PRIVILEGE VALIDATION PASS
[PASS] Task 2 — validation-output.txt does not leak tokens or SecretIDs
LAB SCORE: 4/4 PASS
```

## 10. BREAK — Controlled Failure

**Step 1 — Edit the policy file to a wrong path.** Open your file:

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
# VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl")
```

Change only the `path` line: `path "secret/data/securebank/db"` → `path "secret/data/securebank/database"` (deliberately incorrect — leave the rest of the file unchanged).

**Step 2 — Upload your modified policy to Vault:**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose exec -T vault sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault policy write app-read -' \
  < "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
```

Expected: `Success! Uploaded policy: app-read`. Uploading `/vault/policies/app-read.hcl` — the container's pristine copy — cannot break anything; the denial only appears when *your* edited file is uploaded.

**Step 3 — Re-run the validator and observe the denial:**

```bash
bash ./scripts/validate-approle.sh; echo "exit=$?"
```

Expected: the KV read step reports `permission denied` and the script exits non-zero — a *policy denial*, not a missing secret. Do not broaden the policy to `secret/*` as a shortcut.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the exact database data path.** Reopen the file:

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
# VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl")
```

Set the `path` line back to `path "secret/data/securebank/db"`.

**Step 2 — Re-upload your corrected policy:**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose exec -T vault sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault policy write app-read -' \
  < "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
```

**Step 3 — Re-validate:**

```bash
bash ./scripts/validate-approle.sh
```

Expected: `RESULT: APPROLE LEAST-PRIVILEGE VALIDATION PASS`.

Explain the difference between a missing secret, a wrong KV v2 path and a policy denial.

## 12. EXPLAIN — Engineering Reasoning

1. Why does KV v2 policy syntax include `data/`?
2. Why should the application not receive the root token?
3. What is the difference between SecretID TTL, SecretID use count and client token TTL?
4. Why is the payments path denied even though the same KV engine stores it?
5. What additional controls are needed to deliver AppRole SecretIDs safely in production?

## 13. CHALLENGE — Independent Engineering

Create a second role called `securebank-reporting` that can read one new synthetic reporting secret and cannot read either the database or payments paths.

Acceptance criteria:
- separate policy and role;
- read capability on exactly one KV v2 data path;
- no create, update, delete, list or sudo capabilities;
- positive read test and negative tests for the other two paths;
- short-lived token and SecretID settings documented;
- no secrets committed.

## 14. SOLUTION — Reference Implementation

The base reference policy and scripts are in `labs/module-01-vault/policies`/` and `labs/module-01-vault/scripts`/`. The challenge solution is reserved for instructor material.

## 15. CLEANUP

Run `bash ./scripts/cleanup.sh` from the shared Vault lab directory. It revokes the locally generated AppRole SecretID when possible and deletes the ephemeral environment.

## 16. Evidence Checklist

- [ ] KV v2 mount verified.
- [ ] ACL policy reviewed.
- [ ] AppRole role configuration captured without secrets.
- [ ] Allowed database read passed.
- [ ] Denied payments read passed.
- [ ] Controlled policy failure and repair documented.
- [ ] Independent role challenge completed.
- [ ] Cleanup verified.

## 17. Troubleshooting

| Symptom | Likely cause | Diagnosis |
|---|---|---|
| Permission denied on database read | Policy path or policy attachment wrong | Inspect policy and role token policies |
| Permission denied on AppRole login | RoleID/SecretID invalid, expired or consumed | Generate a fresh SecretID |
| KV mount already exists | Script is being rerun | Confirm mount path and continue; do not create a duplicate mount |
| Policy write fails | Policy file not mounted | Inspect Compose volume and file path |
| SecretID is invalid after validation | Old validator consumed the application SecretID | Use the current validator, which creates and destroys a separate test SecretID; re-run configuration if needed |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 4/4 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L01-02/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

Learner configures KV v2 and AppRole, demonstrates narrowly scoped access and denial, repairs a controlled policy error, completes the independent role challenge and cleans up.
