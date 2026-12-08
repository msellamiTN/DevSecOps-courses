# L02-04 — Scan Exception Governance

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (grader verified locally; VM not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank's image gate will never be fully clean — real releases always carry findings that are not exploitable in context. Regulators accept risk-based exceptions **only** when each one is justified, approved, time-boxed and auditable. An exception without an expiry is a permanent blind spot.

> **Release project — Phase 2/5 — Build & harden.** Your scans (L02-01, L02-03) produced findings that cannot all be patched today; the release still needs a defensible decision per finding. **In:** `fixtures/scan-report.json` (4 findings). **Out:** `exceptions.json` + `triage-note.md` — the governed risk register the release authority reviews. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Build a governed exception register: every exception justified, approved, time-boxed and bound to a real finding; every non-excepted CRITICAL dispositioned in writing.

> **You will produce:** `practice/exceptions.json` (validated register), `practice/triage-note.md` (per-finding dispositions), `practice/validation-evidence.txt` (grader output).

> **Depends on:** L02-01/L02-03 (scan findings). Feeds: exception handling is exercised by the L05-02 capstone evidence gate.

## 3. Learning Objectives
- Distinguish reachable vs. unreachable findings and justify exceptions only for the latter.
- Write exceptions with id, justification, expiry and approver — the minimum auditable record.
- Fail closed on expired or unjustified risk acceptance.
- Disposition every remaining finding (fix / mitigate / exception) in writing.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Report[scan-report.json<br/>external scanner output] --> Triage[Engineering triage:<br/>reachable? exploitable?]
  Triage --> Exc[exceptions.json<br/>justified + approved + expiring]
  Triage --> Note[triage-note.md<br/>per-finding disposition]
  Exc --> Gate[Release gate:<br/>expired or unjustified = REJECT]
  Note --> Gate
```
The scan report is external input — treat its severity labels as claims to verify, not truth. Exceptions are the trust boundary: they deliberately override a gate and therefore demand the strongest audit trail.

## 5. Prerequisites
Python 3.12+, Git, a text editor. L02-01 and L02-03 completed (you know what the findings mean). No scanner needed — the report fixture is provided.

## 6. Starter Environment
- `fixtures/scan-report.json`: trivy-style report — 4 findings (2 CRITICAL, 1 HIGH, 1 MEDIUM) with reachability notes.
- `starter/exceptions.json`: deliberately broken — empty justification, expired date, missing approver.
- `solution/`: a compliant register + triage note.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant SR as scan-report.json
    participant EX as exceptions.json
    participant G as Gate
    Dev->>SR: review findings
    Dev->>EX: justification + expires + approver per id
    EX->>G: validate (fields, dates, length)
    alt expired/empty
        G-->>Dev: FAIL — not defensible
    else governed
        G-->>Dev: PASS — audited risk acceptance
    end
```
A scanner's CRITICAL is not your CRITICAL: severity is computed without reachability context. An **exception** records "we accept this residual risk, for this reason, until this date, approved by this person." In regulated environments (PCI-DSS, SOC 2) exceptions are audit evidence themselves — unsigned or perpetual ones fail audits and, worse, silently suppress findings forever. Expiry forces re-review; `trivy`'s `.trivyignore` and VEX statements are the operational counterparts of this register.

> **Deck variant (lab 02.4):** this lab implements the deck's "Gérer les exceptions" (1,5 h) — the deck applies the same register to the CI gate policy introduced in module 05.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize the register from the starter

- **Working directory:** repository root
- **Target file:** `labs/L02-04-scan-exceptions/practice/exceptions.json` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L02-04 2>/dev/null || git switch practice/L02-04   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice"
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


Create `practice/exceptions.json` — copy this code (intentionally incomplete — you fix every field in Task 2):

```json
{
  "register": "securebank scan exceptions",
  "exceptions": [
    {
      "id": "CVE-2026-10001",
      "justification": "",
      "expires": "2025-01-01",
      "approver": ""
    }
  ]
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice/exceptions.json"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice/exceptions.json")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/starter/exceptions.json" "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice/exceptions.json"
```

</details>

```bash
cat "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/fixtures/scan-report.json" | python3 -c "import json,sys; [print(f['id'], f['severity'], '-', f['note']) for f in json.load(sys.stdin)['findings']]" | tee practice-review.txt
```

### Task 2 — Complete every exception with all four fields

- **Target file:** `practice/exceptions.json`

For each exception set: `id` (CVE-xxxx-nnnn), `justification` (>=20 chars, reachability-based), `expires` (`YYYY-MM-DD`, future), `approver`. The starter entry is intentionally broken — fix it rather than extending it.

<details>
<summary>What makes a justification defensible?</summary>

It must explain *why the finding is not exploitable in this deployment* (e.g. "TLS terminates at ingress; the service never parses client certificates") — not "low priority" or "will fix later". A third party reading only the justification should be able to verify the claim.

</details>

### Task 3 — Set expiry so stale risk acceptance fails closed

- **Target file:** `practice/exceptions.json`

Every `expires` must be a future ISO date. The grader compares against today — a date like the starter's `2025-01-01` fails. Use a realistic review horizon (e.g. 6–12 months).

### Task 4 — Except only findings that exist

- **Target file:** `practice/exceptions.json`

Each `id` must appear in `fixtures/scan-report.json`. Invented ids or typos are rejected — an exception to nothing is how real findings get suppressed.

### Task 5 — Disposition every non-excepted CRITICAL in triage-note.md

- **Target file:** `practice/triage-note.md` (create)

Every CRITICAL finding not covered by an exception must appear in `triage-note.md` with a decision (remediate / mitigate / accept-path). Recommended format: a table of id, severity, reachability, decision — as in `solution/triage-note.md`.

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/validation/verify.py" --target practice | tee "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why must an exception's `id` be provably present in the scan report?
2. What breaks if `expires` allows past dates?

## 10. BREAK — Controlled Failure

**Step 1 — Back up your register, then expire the first exception:**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice/exceptions.json" /tmp/exceptions.bak.json
python3 - <<'PY'
import json,pathlib,subprocess
root=subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip()
p=pathlib.Path(root)/"labs/L02-04-scan-exceptions/practice/exceptions.json"
d=json.loads(p.read_text()); d["exceptions"][0]["expires"]="2020-01-01"
p.write_text(json.dumps(d,indent=2))
PY
```

**Step 2 — Run the grader — Task 3 must fail:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/validation/verify.py" --target practice
```

Expected: `[FAIL] Task 3` — the expired exception is rejected.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the future expiry.** `git checkout` won't help — `practice/` is yours; restore from the backup (or edit the date back with `code`):

```bash
cp /tmp/exceptions.bak.json "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice/exceptions.json"
```

**Step 2 — Re-run the grader — confirm 5/5:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/validation/verify.py" --target practice
```

Expected: `LAB SCORE: 5/5 PASS`. Optional second break: remove one `justification` field and watch Task 2 fail.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why is "reachability" the only honest basis for an exception? Why does expiry convert a permanent blind spot into scheduled re-review? What is the difference between an exception (risk acceptance) and a false positive (scanner error)?

## 13. CHALLENGE — Independent Engineering
Convert `practice/exceptions.json` into an operational `.trivyignore` (ids only) plus a VEX statement (CycloneDX `analysis` fields) for the same findings — the two industry-native forms of this register.

## 14. SOLUTION — Reference Implementation
`solution/exceptions.json` and `solution/triage-note.md` show one compliant disposition. Reachability reasoning varies — yours is graded on structure and completeness, not wording.

## 15. CLEANUP
```bash
rm -f practice-review.txt
# keep practice/ artifacts as your lab evidence
```

## 16. Evidence Checklist
- [ ] `practice/exceptions.json` — all fields, no expired entries, only real finding ids
- [ ] `practice/triage-note.md` — every non-excepted CRITICAL dispositioned
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *Task 4 fails on a real-looking CVE*: the id must match the fixture exactly — copy it from `scan-report.json`, don't retype.
- *Task 3 fails unexpectedly*: check for trailing-space dates or non-ISO formats like `30/06/2027`.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/5), `solution/` passes 5/5, `starter/` fails (2/5). VM run: **NOT RUN** — no external tools required, pure-Python artifacts.

## Definition of Done
Register passes the grader; every exception is justified + approved + unexpired + bound to a real finding; every remaining CRITICAL is dispositioned in writing.
