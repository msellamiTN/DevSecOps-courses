# L06-04 — AI Supply Chain: the Signed AI-BOM

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (grader verified locally; VM not run) · Advanced · 90 minutes

## 1. Business Scenario
The agent is itself a dependency: its model version, MCP tool servers, and system prompt all change its behavior — and all can be swapped maliciously. SecureBank inventories them in an **AI-BOM**, pins each by digest/hash, signs it like an SBOM, and the agent refuses any component not on the list. OWASP ASI04.

> **Release project — AI security.** Phase 4 proved the *image's* bytes; now prove the agent's *composition*. **In:** the agent's model + MCP servers + system prompt. **Out:** `aibom.cdx.json` (pinned AI-BOM) + `verify-evidence.txt` (signed + verified) — L04-01/02's controls applied to AI components. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Author a CycloneDX AI-BOM covering the model, each MCP server (digest-pinned) and the system prompt (hash-pinned), then sign and verify it with cosign.

> **You will produce:** `practice/aibom.cdx.json` (≥3 typed, pinned components), `practice/verify-evidence.txt` (`Verified OK`).

> **Depends on:** L04-01 (SBOM) + L04-02 (signing). Feeds: the startup-check control — agent refuses unlisted components.

## 3. Learning Objectives
- Extend the SBOM discipline to AI components: model, MCP servers, prompt.
- Pin non-image artifacts: servers by `sha256:` version, prompt by `hashes` entry.
- Sign and verify the AI-BOM exactly like an image SBOM.
- Enforce "not on the list → refuse" at agent startup.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  subgraph AI-BOM
    M[machine-learning-model:<br/>d2-reviewer-model]
    S1[application: mcp-git<br/>sha256:...]
    S2[application: mcp-vault<br/>sha256:...]
    P[data: system-prompt<br/>SHA-256 hash]
  end
  M & S1 & S2 & P --> Bom[aibom.cdx.json]
  Bom --> Sig[cosign sign-blob]
  Sig --> Ver[cosign verify-blob<br/>Verified OK]
  Ver --> Gate[Agent startup:<br/>unlisted component = REFUSE]
```
AI is a dependency like any other — inventoried, pinned, signed. An MCP server swapped for a hostile twin fails the startup check exactly like a swapped image digest fails promotion.

## 5. Prerequisites
Cosign (L04-02 toolchain), Python 3.12+. No cluster or model endpoint needed — the BOM is metadata.

## 6. Starter Environment
- `starter/aibom.cdx.json`: lists only the app — no model, no MCP servers, no prompt.
- `solution/`: complete pinned AI-BOM + verify evidence.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant M as Model/artifact
    participant B as aibom.cdx.json
    participant P as Provenance
    participant D as Trust decision
    M->>B: declare components + licenses
    B->>P: origin + signature + hashes
    P-->>Dev: verified chain
    Dev->>D: deploy / quarantine / reject
    Note over Dev,D: AI supply chain = same rigor as code
```
CycloneDX 1.6 types these components natively: `machine-learning-model`, `application` (your MCP servers), `data`/`file` (the prompt). Version pinning differs by component: an MCP server is an image-like artifact → `sha256:` version; a prompt is content → `hashes` entry. Signing transfers M04's whole argument: *what's not signed and traced doesn't run.*

> **Deck variant (lab 06.4):** the deck's AI-BOM with `machine-learning-model`, `mcp-*` servers at `sha256:`, `system-prompt` hash, `cosign sign-blob --bundle` + `Verified OK`.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Extend the AI-BOM to ≥3 component types

- **Target file:** `practice/aibom.cdx.json`

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L06-04 2>/dev/null || git switch practice/L06-04   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice"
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


Create `practice/aibom.cdx.json` — copy this code:

```json
{
  "bomFormat": "CycloneDX",
  "specVersion": "1.6",
  "components": [
    {"type": "application", "name": "d2-notes-api", "version": "0.4"}
  ]
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/starter/aibom.cdx.json" "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
```

</details>

### Task 2 — Add the ML model

- **Target file:** `practice/aibom.cdx.json`

`{"type": "machine-learning-model", "name": "d2-reviewer-model", "version": "<model-version>", "hashes": [{"alg": "SHA-256", "content": "..."}]}`

### Task 3 — Inventory + pin each MCP server

- **Target file:** `practice/aibom.cdx.json`

One `application` component per MCP server, `version` = `sha256:<digest>` — an unpinned tool server is an uncontrolled dependency.

### Task 4 — Pin the system prompt by hash

- **Target file:** `practice/aibom.cdx.json`

`{"type": "data", "name": "system-prompt", "hashes": [{"alg": "SHA-256", "content": "<sha256 of the prompt file>"}]}` — compute it with `sha256sum` on a real prompt file.

<details>
<summary>Why hash the prompt?</summary>

The system prompt *is* executable configuration. If someone swaps it for "exfiltrate secrets", the hash changes and the startup check refuses.

</details>

### Task 5 — Sign and verify

- **Target file:** `practice/verify-evidence.txt`

```bash
cosign sign-blob --bundle practice/aibom.bundle --key cosign.key "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" --yes
cosign verify-blob --bundle practice/aibom.bundle --key cosign.pub "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" 2>&1 \
  | tee "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/verify-evidence.txt"   # expect Verified OK
```

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/validation/verify.py" --target practice | tee "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why can't the system prompt use a `version` field alone?
2. What does the startup check do that signing alone doesn't?

## 10. BREAK — Controlled Failure
**Step 1 — Back up the AI-BOM, then drop the prompt's `hashes` entry** (an unlisted-content swap becomes undetectable):

```bash
cp "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" /tmp/aibom.bak.json
python3 - <<'PY'
import json,pathlib,subprocess
root=subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip()
p=pathlib.Path(root)/"labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
d=json.loads(p.read_text())
for c in d["components"]:
    if "prompt" in c.get("name",""): c.pop("hashes",None)
p.write_text(json.dumps(d,indent=2))
PY
```

**Step 2 — Run the grader — Task 4 must fail:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/validation/verify.py" --target practice
```

Expected: `[FAIL] Task 4`.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the `hashes` entry** — from the backup, or by recomputing `sha256sum` on the prompt file:

```bash
cp /tmp/aibom.bak.json "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
```

**Step 2 — Re-sign the BOM** (its bytes changed → the old bundle is stale) and re-verify:

```bash
cd "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain"
cosign sign-blob --bundle practice/aibom.bundle --key cosign.key "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" --yes
cosign verify-blob --bundle practice/aibom.bundle --key cosign.pub "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
```

Expected: `Verified OK`.

**Step 3 — Confirm the grader:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/validation/verify.py" --target practice
```

Expected: `LAB SCORE: 5/5 PASS`.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: is an MCP server an application or a library? (Doesn't matter for the control — what matters is that it's inventoried + pinned + signed.) What class of attack does the startup check address?

## 13. CHALLENGE — Independent Engineering
Write the startup gate: a script that loads the AI-BOM and exits non-zero if a requested tool server isn't listed with a matching digest — then unit-test it against `mcp-evil`.

## 14. SOLUTION — Reference Implementation
`solution/aibom.cdx.json` shows all four component types pinned. Hashes are examples — compute yours against real artifacts.

## 15. CLEANUP
Nothing running — artifacts only. Remove `aibom.bundle` and lab keys per L04-02's key hygiene.

## 16. Evidence Checklist
- [ ] `practice/aibom.cdx.json` — model + pinned MCP servers + hashed prompt
- [ ] `practice/verify-evidence.txt` — `Verified OK`
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *Task 3 fails*: `version` must literally start `sha256:` — a bare hex digest doesn't count.
- *Verify fails after editing the BOM*: re-sign — the signature binds the exact bytes.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/5), `solution/` passes 5/5, `starter/` fails (0/5). VM run: **NOT RUN** — requires cosign (L04-02 toolchain).

## Definition of Done
AI-BOM covers model + pinned MCP servers + hashed prompt; signed and verified; grader 5/5.
