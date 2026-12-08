# L05-03 — Release Evidence Pack

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (grader verified locally; VM not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank's release authority won't accept a verbal "the labs passed" — they need a dossier: every artifact collected, indexed, and bound by digest so anyone can recompute hashes and detect tampering. This is the folder the auditor opens first.

> **Release project — Phase 5/5 — Secure pipeline & release.** Before the capstone decision, assemble the proof. **In:** artifacts produced across phases 0–4 (sample set provided). **Out:** `evidence/` + `evidence-index.json` + `manifest.md` — the same digest-binding discipline L05-02's capstone manifest enforces at scale. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Collect the lab artifacts into `practice/evidence/`, index each with its sha256 digest and a description, and write the manifest that explains what each artifact proves.

> **You will produce:** `practice/evidence/` (artifact files), `practice/evidence-index.json` (digest index), `practice/manifest.md` (reviewer-facing summary), `practice/validation-evidence.txt` (grader output).

> **Depends on:** artifacts from any earlier labs (fixtures provided so the lab is runnable standalone). Feeds: L05-02 — the index format mirrors the capstone manifest's evidence entries.

## 3. Learning Objectives
- Assemble a review-ready evidence folder with consistent naming.
- Bind each artifact by sha256 so staleness/tampering is detectable.
- Distinguish *index* (machine-checkable) from *manifest* (human summary).
- Recognize why "collect evidence at the end" fails — evidence is produced per phase.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  subgraph Phases
    A[l00-01 readiness] --> EV
    B[l02-01 triage] --> EV
    C[l04-02 signing policy] --> EV
    D[l05-01 policy report] --> EV
  end
  EV[evidence/ folder] --> Hash[sha256 per file]
  Hash --> Idx[evidence-index.json<br/>machine-checkable]
  Idx --> Man[manifest.md<br/>reviewer summary]
  Man --> Gate[Release authority:<br/>recompute, compare, decide]
```
The digest is the trust boundary: the index is only honest if recomputing each file's hash reproduces the recorded value. That property lets a reviewer verify the pack without trusting the author.

## 5. Prerequisites
Python 3.12+, Git, `sha256sum` (coreutils — present on Linux/macOS/WSL2; Git Bash has it too). No external services needed — sample artifacts are provided.

## 6. Starter Environment
- `fixtures/sample-evidence/`: four artifacts standing in for earlier labs' output.
- `starter/evidence-index.json`: one incomplete entry (empty sha256/description).
- `solution/`: a complete, hash-valid pack.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant E as Evidence files
    participant H as sha256sum
    participant X as evidence-index.json
    participant G as Gate
    Dev->>E: collect per-lab outputs
    E->>H: hash each artifact
    H-->>Dev: sha256 values
    Dev->>X: entries: file + hash + description
    X->>G: completeness + integrity check
    G-->>Dev: tamper-evident pack
```
An evidence pack answers "prove it" once, permanently: rather than re-running every lab, the reviewer recomputes digests. Two documents, two audiences — the **index** is JSON a gate consumes; the **manifest** is prose a human reads. This is exactly what L05-02's `capstone-manifest.json` does across 13 controls.

> **Deck variant (lab 05.3):** the deck's "Dossier de preuves" (1,5 h) — same deliverable; the deck collects `evidence/NN.*` files per module.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Stage the evidence folder

- **Working directory:** `labs/L05-03-evidence-pack`
- **Target:** `practice/evidence/`

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L05-03 2>/dev/null || git switch practice/L05-03   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence"
cp "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/fixtures/sample-evidence/*" "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence"/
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


Create `practice/evidence-index.json` — copy this code:

```json
{
  "pack": "securebank release evidence index",
  "entries": [
    {
      "lab": "L00-01",
      "file": "l00-01-readiness.txt",
      "sha256": "",
      "description": ""
    }
  ]
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence-index.json"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence-index.json")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/starter/evidence-index.json" "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence-index.json"
```

</details>

### Task 2 — Complete the index fields

- **Target file:** `practice/evidence-index.json`

Compute real digests and fill every entry: `lab`, `file`, `sha256` (lowercase 64-hex), `description`.

```bash
cd "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence" && sha256sum *
```

<details>
<summary>Digest discipline</summary>

Paste `sha256sum` output verbatim — retyping a hash always fails verification. The whole point is machine-checkable binding.

</details>

### Task 3 — Verify each hash actually matches the file

- **Target file:** `practice/evidence-index.json`

The grader recomputes every digest against `practice/evidence/<file>` — a mismatch means the artifact changed after indexing (stale evidence) or the file wasn't copied (broken reference).

### Task 4 — Cover all four required artifacts

- **Target file:** `practice/evidence-index.json`

The pack must index `l00-01-readiness.txt`, `l02-01-triage-summary.md`, `l04-02-signing-policy.json`, `l05-01-policy-report.json` — a pack that silently drops a phase is a pack that hides a gap.

### Task 5 — Write manifest.md

- **Target file:** `practice/manifest.md` (create)

For each artifact: what it proves, which control it evidences, why the sha256 binds it. More than a listing — the reviewer's executive summary.

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/validation/verify.py" --target practice | tee "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why does a hash mismatch fail closed rather than warn?
2. What do index and manifest each optimize for?

## 10. BREAK — Controlled Failure
**Step 1 — Tamper one artifact after indexing** (the hash binding must break):

```bash
echo "tampered" >> "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence/l00-01-readiness.txt"
```

**Step 2 — Run the grader — Task 3 must fail:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/validation/verify.py" --target practice
```

Expected: `[FAIL] Task 3`.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the artifact from the fixture:**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/fixtures/sample-evidence/l00-01-readiness.txt" "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence/l00-01-readiness.txt"
```

**Step 2 — Re-run the grader — confirm 5/5:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/validation/verify.py" --target practice
```

Expected: `LAB SCORE: 5/5 PASS`. The lesson: post-index mutation is indistinguishable from tampering.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why collect evidence per-phase rather than reconstructing at the end? What can a digest *not* prove about an artifact (hint: authenticity of content vs. integrity of bytes)?

## 13. CHALLENGE — Independent Engineering
Generate `evidence-index.json` programmatically: a small script that walks `evidence/`, computes digests and emits the index — because hand-maintained indexes drift.

## 14. SOLUTION — Reference Implementation
`solution/` contains a hash-valid pack. Your descriptions may differ; digests must match byte-for-byte since the fixtures are fixed.

## 15. CLEANUP
```bash
# evidence/ contents are your lab artifacts — keep them
```

## 16. Evidence Checklist
- [ ] `practice/evidence/` — all four artifacts
- [ ] `practice/evidence-index.json` — complete fields, valid digests
- [ ] `practice/manifest.md` — reviewer summary
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *sha256 mismatch after copy*: check line-ending conversion (Git autocrlf rewrites text files — hash the file *in place*, not before copying).
- *"missing" required file*: names must match exactly, including case.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/5), `solution/` passes 5/5, `starter/` fails (1/5). VM run: **NOT RUN** — pure-Python artifacts, no external tools.

## Definition of Done
Pack staged, indexed with valid digests, all required artifacts covered, manifest written, grader 5/5.
