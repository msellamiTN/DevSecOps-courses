# L01-03 — Integrate a Containerized Application with Vault

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Practitioner · **Target duration:** 105 minutes

## 1. Business Scenario

SecureBank's transaction API needs a database credential at runtime. The platform team prohibits secrets in source code, container layers, committed environment files and application logs.

> **Release project — Phase 1/5 — Secrets at runtime.** Close the loop: the containerized app authenticates with its AppRole, reads the DB credential, redacts it from output and revokes its own token. **In:** policy + AppRole files (L01-02). **Out:** `app.py` + `app-output.txt` showing runtime retrieval with `[REDACTED]` — the pattern every SecureBank service follows. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Run a minimal containerized application that authenticates to Vault using AppRole, retrieves a KV v2 database record at runtime, and proves that the password is not displayed in application output.

> **You will produce:** `practice/app.py` (working AppRole client), `practice/app-output.txt` (run evidence with redacted secret), `practice/validation-evidence.txt` (grader output).

## 3. Learning Objectives

- Explain the difference between build-time and runtime secrets.
- Authenticate an application through AppRole.
- Retrieve a KV v2 secret using the Vault HTTP API.
- Keep application credentials outside the image and mount them read-only.
- Run the application with a non-root identity and reduced container privileges.
- Explain the limitations of a file-delivered SecretID and propose a production workload identity alternative.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart LR
  Creds[Local AppRole credential files] -->|read-only mount| App[SecureBank Python container]
  App -->|AppRole login| Vault[Vault API]
  Vault -->|short-lived token| App
  App -->|KV v2 read| Vault
  Vault -->|username + password| App
  App -->|redacted output only| Evidence[Lab evidence]
```

The root token is not mounted into the application container. The application receives only its RoleID and one-use SecretID.

## 5. Prerequisites

- L01-01 and L01-02 completed.
- Vault container is running.
- `.app-credentials/role_id` and `.app-credentials/secret_id` exist.
- Docker BuildKit / Docker Compose plugin available.

## 6. Starter Environment

- `labs/module-01-vault/app/Dockerfile`
- `labs/module-01-vault/app/app.py`
- `labs/module-01-vault/compose.yaml`

The Python sample uses only the standard library. The image defaults to UID/GID 10001. Compose overrides this with the non-root host UID/GID recorded in the ignored `.env` file so mounted credential files remain readable without broadening their permissions. The container still uses a read-only filesystem, dropped Linux capabilities, no-new-privileges and a small temporary filesystem.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant App as app.py
    participant V as Vault :8200
    participant KV as KV v2 secret
    App->>V: POST /v1/auth/approle/login
    V-->>App: client token
    App->>KV: GET /v1/secret/data/securebank/db
    KV-->>App: username + password [REDACTED]
    App->>V: POST /v1/auth/token/revoke-self
    V-->>App: token revoked — least privilege honored
```

A secret should be retrieved at runtime through an authenticated and authorized channel. Building a secret into an image makes it available to anyone who can inspect image layers or build metadata. Passing secrets through command-line arguments or logs can also expose them.

AppRole is used here to teach machine authentication. In production, prefer an identity-native mechanism such as Kubernetes auth, JWT/OIDC or cloud workload identity where appropriate. If AppRole is used, SecretID delivery, wrapping, storage, renewal and revocation must be engineered explicitly.

> **Deck variant (lab 01.4):** the deck extends this integration with **Vault Agent** (sidecar that authenticates, renders the secret to a file and renews the token so the app never handles auth itself). Here the app calls Vault directly so you see the full AppRole login → read → revoke-self lifecycle; Vault Agent rotation is a planned follow-on lab.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Implement runtime Vault retrieval in `practice/app.py`

- **Working directory:** repository root
- **Target file:** `labs/L01-03-vault-app-integration/practice/app.py` (create from `starter/app.py.template`)
- **Goal:** Authenticate via `/v1/auth/approle/login`, read `secret/data/securebank/db`, print `Database password: [REDACTED]`, and call `/v1/auth/token/revoke-self`.

1. Create your practice branch and directory:

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
   git checkout main && git pull   # sync the latest course content
   git switch -c practice/L01-03 2>/dev/null || git switch practice/L01-03   # create or reuse your branch
   git merge main --no-edit   # carry the latest fixes onto it
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice"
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


2. Create `practice/app.py` — paste this **complete** implementation (AppRole login → KV v2 read → self-revocation; the password is never printed, only `[REDACTED]`). Paste the *whole* file — do not merge it with a partial skeleton:

   ```python
   #!/usr/bin/env python3
   """L01-03: AppRole login + KV v2 read + token self-revocation (stdlib only)."""
   from __future__ import annotations

   import json
   import os
   import urllib.error
   import urllib.request
   from pathlib import Path


   def vault_request(url: str, method: str = "GET", payload: dict | None = None, token: str | None = None) -> dict:
       headers = {"Content-Type": "application/json"}
       if token:
           headers["X-Vault-Token"] = token
       data = json.dumps(payload).encode("utf-8") if payload is not None else None
       req = urllib.request.Request(url, data=data, headers=headers, method=method)
       with urllib.request.urlopen(req, timeout=5) as resp:
           body = resp.read().decode("utf-8")
           return json.loads(body) if body else {}


   def main() -> int:
       vault_addr = os.environ["VAULT_ADDR"].rstrip("/")
       kv_path = os.environ["VAULT_KV_PATH"].lstrip("/")
       role_id = Path(os.environ["VAULT_ROLE_ID_FILE"]).read_text(encoding="utf-8").strip()
       secret_id = Path(os.environ["VAULT_SECRET_ID_FILE"]).read_text(encoding="utf-8").strip()

       login = vault_request(
           f"{vault_addr}/v1/auth/approle/login",
           method="POST",
           payload={"role_id": role_id, "secret_id": secret_id},
       )
       client_token = login.get("auth", {}).get("client_token")
       if not client_token:
           raise RuntimeError("AppRole login response contained no client token")
       print("APPROLE_LOGIN: PASS")

       secret = vault_request(f"{vault_addr}/v1/{kv_path}", token=client_token)
       fields = secret.get("data", {}).get("data", {})
       username = fields.get("username")
       password = fields.get("password")
       if not username or not password:
           raise RuntimeError("Expected database fields missing from KV v2 response")
       print("KV_V2_READ: PASS")
       print(f"Database username: {username}")
       print("Database password: [REDACTED]")

       vault_request(f"{vault_addr}/v1/auth/token/revoke-self", method="POST", payload={}, token=client_token)
       print("TOKEN_REVOKE: PASS")
       return 0


   if __name__ == "__main__":
       try:
           raise SystemExit(main())
       except FileNotFoundError as exc:
           raise SystemExit(f"Missing credential file: {exc.filename} — run: bash labs/module-01-vault/scripts/run-app.sh")
       except urllib.error.HTTPError as exc:
           if exc.code == 400:
               hint = "SecretID consumed or expired — run: bash labs/module-01-vault/scripts/run-app.sh"
           else:
               hint = "policy denied — check the app-read policy path from L01-02 (secret/data/securebank/db)"
           raise SystemExit(f"Vault HTTP {exc.code} — {hint}")
       except urllib.error.URLError as exc:
           raise SystemExit(f"Vault unreachable ({exc.reason}) — start it: cd labs/module-01-vault && docker compose up -d")
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py")
   ```

   <details>
   <summary>Terminal shortcut — copy the finished file instead of pasting</summary>

   ```bash
   cp "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/solution/app.py" \
     "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"
   ```
   One command, no editor, no merge — the file is complete and compiles. Still read the code above: §12 asks you to explain it.

   </details>

   <details>
   <summary>Challenge yourself — implement it from the TODO skeleton instead</summary>

   `starter/app.py.template` ships the same file with `raise NotImplementedError` where the three API calls belong. Copy it and write the calls yourself:
   ```bash
   cp "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/starter/app.py.template" \
     "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"
   ```
   The grader requires `/v1/auth/approle/login` and `/v1/auth/token/revoke-self` in the source and no remaining TODO markers.

   </details>

   <details>
   <summary>Reference — the baseline lives in labs/module-01-vault/app/app.py</summary>

   The container image ships the same flow at `labs/module-01-vault/app/app.py`. Compare yours — the required markers are `APPROLE_LOGIN`, `KV_V2_READ`, `TOKEN_REVOKE`, `Database username:` and `Database password: [REDACTED]`.

   </details>

3. **Verify syntax:**

   ```bash
   python3 -m py_compile "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"
   ```

### Task 2 — Build and run the container with your `practice/app.py`

- **Working directory:** `labs/module-01-vault`/`
- **Target file:** `labs/L01-03-vault-app-integration/practice/app-output.txt` (create)

1. **Run the helper script** — one command that issues a fresh one-use SecretID, builds the image, runs your `practice/app.py`, and saves the evidence file:

   ```bash
   cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
   bash ./scripts/run-app.sh
   ```

   Expected: `APPROLE_LOGIN: PASS` → `KV_V2_READ: PASS` → `TOKEN_REVOKE: PASS` and `Database password: [REDACTED]`, saved to `practice/app-output.txt`. Safe to repeat — the SecretID is regenerated on every run, so re-runs never fail with HTTP 400.

   <details>
   <summary>Manual equivalent — the three stages run-app.sh performs</summary>

   ```bash
   cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
   bash ./scripts/configure-approle.sh   # fresh one-use SecretID — consumed on every run
   docker compose --profile application build app
   docker compose --profile application run \
     -v "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py:/app/app.py:ro" \
     app | tee "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app-output.txt"
   ```

   </details>

   Troubleshooting (the app itself prints a fix hint for each of these):
   - `NotImplementedError` → `practice/app.py` still holds the skeleton — repaste the complete file from Task 1.
   - `SyntaxError` → a partial paste left stray lines; overwrite the file completely with the `cp` shortcut above — never merge.
   - `HTTP Error 400` on `APPROLE_LOGIN` → the one-use SecretID was consumed; just re-run `bash ./scripts/run-app.sh` — it regenerates it.
   - `Missing credential file` / `FileNotFoundError` → same cure: `bash ./scripts/run-app.sh`.
   - `Vault unreachable` → `cd labs/module-01-vault && docker compose up -d`, then re-run the script.

<details>
<summary>Hint — Compare against reference only after trying</summary>

If you get stuck on the urllib JSON payload, inspect `labs/module-01-vault/app/app.py` after attempting your implementation.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why is a *runtime* Vault read safer than baking the secret into the image at build time?
2. What proves in `app-output.txt` that the password was retrieved but not leaked?

Run the local grader from the repository root:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — practice/app.py compiles and implements AppRole login + revoke-self
[PASS] Task 2 — app-output.txt records PASS markers and [REDACTED] password
[PASS] Task 2 — app-output.txt contains no leaked token or password
LAB SCORE: 3/3 PASS
```

## 10. BREAK — Controlled Failure

**Step 1 — Hide the SecretID file** (do not delete it — rename so you can restore if needed):

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
mv .app-credentials/secret_id .app-credentials/secret_id.bak
```

**Step 2 — Run the app and observe the login failure.** Use the raw compose command — `run-app.sh` would regenerate the SecretID and mask the fault:

```bash
docker compose --profile application run \
  -v "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py:/app/app.py:ro" app 2>&1 | tail -5; echo "exit=$?"
```

Expected: the app exits non-zero with `Missing credential file: /run/credentials/secret_id` (the app's own hint line, not a traceback). The failed container stays `Exited` — inspect it in Portainer (**Home → local**), a real post-mortem use case. Do not print or paste the real SecretID into the terminal transcript or evidence.

Alternative break — consume the one-use SecretID once, then run again without regenerating: the second run is rejected because the SecretID was already consumed.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the credentials file:**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
mv .app-credentials/secret_id.bak .app-credentials/secret_id 2>/dev/null || true
```

**Step 2 — Regenerate + re-run in one command:**

```bash
bash ./scripts/run-app.sh
```

Expected: `APPROLE_LOGIN`, `KV_V2_READ`, `TOKEN_REVOKE` all `PASS` — the script issues a fresh SecretID before running, so the consumed one can't block you.

Use the troubleshooting chain and explain whether the failure occurred before authentication, during authentication or during secret authorization.

## 12. EXPLAIN — Engineering Reasoning

1. Why is a read-only mount preferable to copying credentials into the image?
2. Why does the application not need the root token?
3. What risks remain when a SecretID is delivered as a local file?
4. Why is redacting the password from logs necessary but not sufficient?
5. How would Kubernetes auth or cloud workload identity change the bootstrap process?

## 13. CHALLENGE — Independent Engineering

Modify the sample application to retrieve a second, separately authorized configuration value without printing its value. Prove that an identity without the required policy cannot retrieve it.

Acceptance criteria:
- no secret in source, Dockerfile, image build arguments or logs;
- no root token in application environment;
- minimum required policy capabilities;
- negative authorization test;
- redacted evidence and documented residual risk.

## 14. SOLUTION — Reference Implementation

The baseline application and Dockerfile are in `labs/module-01-vault/app`/`. The independent challenge solution is instructor-owned.

## 15. CLEANUP

From `labs/module-01-vault`/`:

```bash
bash ./scripts/cleanup.sh
```

The script attempts to revoke the local SecretID, removes containers, and deletes local credentials and the generated development token.

## 16. Evidence Checklist

- [ ] Application image built.
- [ ] Runtime AppRole login succeeded.
- [ ] KV v2 read succeeded.
- [ ] Password and token were not printed.
- [ ] Non-root and read-only controls inspected.
- [ ] Controlled authentication failure reproduced.
- [ ] Independent challenge completed.
- [ ] Cleanup verified.

## 17. Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| Application cannot reach Vault | Service name or container network issue | Use `http://vault:8200` inside the Compose network |
| AppRole login rejected | SecretID missing, expired or already consumed | Reconfigure AppRole to generate a new one-use SecretID |
| KV read denied | Policy does not grant the requested path | Inspect the KV v2 data path and policy |
| Credential file permission denied | Mount or file mode issue | Check local directory/file permissions and read-only mount |
| Application exits with missing fields | Wrong secret schema or KV path | Inspect the key names without printing secret values |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L01-03/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

Learner integrates the application with Vault, proves runtime authentication and least-privilege secret retrieval, diagnoses an authentication failure, explains residual risks and cleans up.
