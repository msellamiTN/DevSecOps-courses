# L06-02 — Agent Identity and Short-Lived Secrets

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (grader verified locally; VM not run) · Advanced · 2 hours

## 1. Business Scenario
SecureBank's review agent needs CI secrets to do its job — but an agent identity is a *machine* identity: it gets its own AppRole, reads exactly one path, and holds a token that dies in 15 minutes. It must never borrow a human's credentials, never touch prod, and never see a secret inside its prompt context.

> **Release project — Phase 1/5 extension (AI).** L01-02 gave the app a machine identity; the agent gets the same treatment with tighter TTL and scope. **In:** running Vault (L01-01). **Out:** `agent-reviewer.hcl` + `approle-config.txt` + `deny-evidence.txt` — one identity, one path, 15-minute tokens, proven denial on prod. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Write a deny-by-default Vault policy reading only `secret/data/d2-app/ci`, create a dedicated `agent-reviewer` AppRole with a 15-minute TTL, and prove the agent token gets 403 on the prod path.

> **You will produce:** `practice/agent-reviewer.hcl` (least-privilege policy), `practice/approle-config.txt` (role + TTL evidence), `practice/deny-evidence.txt` (403 on prod).

> **Depends on:** L01-02 (AppRole + policies). Feeds: the gateway (L06-03) issues tool calls under this identity.

## 3. Learning Objectives
- Give each agent a dedicated identity — never a shared human or pipeline account.
- Write a Vault policy where the only granted path is the one the task needs.
- Bound token lifetime (15m TTL) so leaked context dies quickly.
- Prove a negative: the prod path returns 403 for the agent.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Agent[Review agent<br/>own AppRole] -->|login| AR[auth/approle/role/<br/>agent-reviewer]
  AR -->|token 15m<br/>policy: agent-reviewer| V[Vault]
  V -->|read| CI[secret/data/d2-app/ci<br/>ALLOWED]
  V -->|403 deny-by-default| Prod[secret/data/d2-app/prod<br/>DENIED]
  Prod -.x.- Ctx[prompt context:<br/>token never enters]
```
Deny-by-default is the trust boundary: anything the policy doesn't name is refused — an injected instruction can't widen the agent's access, only its requests.

## 5. Prerequisites
Vault dev server running (L01-01), `VAULT_ADDR`/`VAULT_TOKEN` set, AppRole concepts from L01-02.

## 6. Starter Environment
- `starter/agent-reviewer.hcl`: deliberately over-broad — wildcard `d2-app/*` + `sys/*` access.
- `solution/`: deny-by-default policy + role/deny captures.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant A as Agent
    participant V as Vault
    participant P as agent-reviewer.hcl
    participant S as Secrets
    A->>V: AppRole login (agent identity)
    V->>P: attach policy — read-only, one path
    P-->>V: capabilities [read] on d2-app only
    A->>S: GET secret/data/d2-app/*
    S-->>A: allowed
    A->>S: GET sys/* or write attempt
    S-->>A: 403 — scoped identity enforced
```
An agent's blast radius = its token's scope × TTL. Per-agent identity makes attribution exact; deny-by-default makes injection attempts harmless (worst case: the agent *asks* for prod, gets 403, and the ask is logged); short TTL bounds any leak; "no secret in context" keeps tokens in tools, never in prompts where they could be exfiltrated by output.

> **Deck variant (lab 06.2):** the deck's flow — `policies/agent-reviewer.hcl` reading `secret/data/d2-app/ci`, `token_ttl=15m`, and the proven `403` on `secret/d2-app/prod`.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Write the deny-by-default policy

- **Target file:** `practice/agent-reviewer.hcl`

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L06-02 2>/dev/null || git switch practice/L06-02   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice"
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


Create `practice/agent-reviewer.hcl` — copy this code (deliberately too broad — you tighten it):

```hcl
# Agent policy — TOO BROAD: tighten to one read-only path.
path "secret/data/d2-app/*" {
  capabilities = ["read", "list"]
}
path "sys/*" {
  capabilities = ["read"]
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/agent-reviewer.hcl")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/starter/agent-reviewer.hcl" "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"
```

</details>

Replace both wildcard blocks with exactly one:

```hcl
path "secret/data/d2-app/ci" {
  capabilities = ["read"]
}
```

### Task 2 — Apply the policy + create the 15m AppRole

- **Target file:** `practice/approle-config.txt`

```bash
vault policy write agent-reviewer "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"
{ vault write auth/approle/role/agent-reviewer \
    token_policies="agent-reviewer" token_ttl=15m token_max_ttl=30m
  vault read auth/approle/role/agent-reviewer; } \
  | tee "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/approle-config.txt"
```

<details>
<summary>Why 15 minutes?</summary>

TTL bounds the damage window of a leaked token — and an agent's token can be leaked by its own output. Renewal happens under the AppRole identity, not by re-issuing credentials.

</details>

### Task 3 — Authenticate as the agent

```bash
ROLE_ID=$(vault read -field=role_id auth/approle/role/agent-reviewer/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/agent-reviewer/secret-id)
export AGENT_TOKEN=$(vault write -field=token auth/approle/login role_id=$ROLE_ID secret_id=$SECRET_ID)
```

### Task 4 — Prove the prod path denies

- **Target file:** `practice/deny-evidence.txt`

```bash
VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/prod \
  2>&1 | tee "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/deny-evidence.txt"
# expect: Code: 403. permission denied
# contrast: VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/ci  → reads fine
```

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/validation/verify.py" --target practice | tee "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 4/4 PASS`.

**Knowledge check** before running:
1. Why is deny-by-default stronger than listing denied paths?
2. What does the 403 prove that a policy review alone doesn't?

## 10. BREAK — Controlled Failure
**Step 1 — Upload the too-broad starter policy** (`secret/data/d2-app/*` wildcard):

```bash
vault policy write agent-reviewer "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/starter/agent-reviewer.hcl"
```

**Step 2 — Re-login as the agent** (mint a fresh token bound to the updated policy):

```bash
ROLE_ID=$(vault read -field=role_id auth/approle/role/agent-reviewer/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/agent-reviewer/secret-id)
export AGENT_TOKEN=$(vault write -field=token auth/approle/login role_id=$ROLE_ID secret_id=$SECRET_ID)
```

**Step 3 — Attempt the out-of-lane read — it now succeeds:**

```bash
VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/prod
```

Expected: the secret **reads** — the agent escaped its lane (this is the violation, not a pass).

**Step 4 — Run the grader — Task 2 must fail:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/validation/verify.py" --target practice
```

Expected: `[FAIL] Task 2`.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Re-apply your least-privilege policy:**

```bash
vault policy write agent-reviewer "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"
```

**Step 2 — Mint a fresh token:**

```bash
export AGENT_TOKEN=$(vault write -field=token auth/approle/login role_id=$ROLE_ID secret_id=$SECRET_ID)
```

**Step 3 — Re-capture the 403 on the prod path:**

```bash
VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/prod   # expect: Code: 403
```

**Step 4 — Confirm the grader:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/validation/verify.py" --target practice
```

Expected: `LAB SCORE: 4/4 PASS`. Diagnosis habit: `vault token capabilities $AGENT_TOKEN secret/data/d2-app/prod` shows exactly what a token may do.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why does "the agent never sees the token" matter (token lives in the tool wrapper, not the prompt)? Which of identity/scope/TTL/context-hygiene covers which failure?

## 13. CHALLENGE — Independent Engineering
Add `vault audit` (L01-01's audit device) review: produce a log line proving the denied prod read was *recorded*, not just refused.

## 14. SOLUTION — Reference Implementation
`solution/` shows the deny-by-default policy, role config (15m), and the 403 capture. Your role ids/tokens differ — expected.

## 15. CLEANUP
```bash
vault policy delete agent-reviewer; vault delete auth/approle/role/agent-reviewer
```

## 16. Evidence Checklist
- [ ] `practice/agent-reviewer.hcl` — single read-only path
- [ ] `practice/approle-config.txt` — dedicated role, token_ttl=15m
- [ ] `practice/deny-evidence.txt` — 403 on prod
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 4/4 PASS`

## 17. Troubleshooting
- *`403` on the CI path too*: the token wasn't minted with `token_policies=agent-reviewer` — re-login after fixing the role.
- *Stale broad access*: policy changes apply to *new* tokens — revoke/re-login before re-testing.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/4), `solution/` passes 4/4, `starter/` fails (0/4). VM run: **NOT RUN** — requires Vault (available per L01-01).

## Definition of Done
Dedicated agent AppRole, deny-by-default policy, 15m TTL, proven 403 on prod; grader 4/4.
