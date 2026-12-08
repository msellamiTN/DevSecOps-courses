# L03-04 — Findings Triage and OWASP ASVS Mapping

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (grader verified locally; VM not run) · Practitioner · 2 hours

## 1. Business Scenario
Module 03 produced findings from three different tools in three different formats. Before SecureBank's release review, every finding must be normalized into one register and mapped to an OWASP ASVS requirement — so a third party can verify each disposition against a numbered control rather than trusting a scanner's word.

> **Release project — Phase 3/5 — Application security testing.** The three scans are done; now prove each finding was *dispositioned*, not just detected. **In:** `fixtures/` SAST + SCA + DAST findings (6 total). **Out:** `findings-register.json` + `triage-summary.md` — the auditable triage record the capstone gate ingests. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Normalize every SAST/SCA/DAST finding into a single register — each entry mapped to an ASVS requirement, given a decision, and backed by evidence — then summarize the dispositions.

> **You will produce:** `practice/findings-register.json` (complete, schema-valid), `practice/triage-summary.md` (per-severity dispositions), `practice/validation-evidence.txt` (grader output).

> **Depends on:** L03-01/02/03 (the findings themselves). Feeds: the register format is what L05-02's manifest consumes as sast/sca/dast evidence.

## 3. Learning Objectives
- Normalize heterogeneous scanner output into a single findings register.
- Map each finding to an OWASP ASVS requirement (`Vx.y.z`) so dispositions are third-party verifiable.
- Apply a consistent decision taxonomy: fix / mitigate / accept / exception.
- Require written justification for risk-accepting decisions and evidence for all.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  SAST[sast-findings.json] --> Reg[findings-register.json]
  SCA[sca-findings.json] --> Reg
  DAST[dast-findings.json] --> Reg
  Reg -->|each finding| Map[ASVS requirement Vx.y.z]
  Reg -->|each finding| Dec[Decision + evidence]
  Map --> Sum[triage-summary.md]
  Dec --> Sum
  Sum --> Gate[Release review:<br/>unmapped or unproven = REJECT]
```
Scanner output is untrusted input — ids, severities and even existence are claims the register must capture faithfully (no missing, no invented entries) before disposition.

## 5. Prerequisites
Python 3.12+, Git, a text editor. L03-01→L03-03 completed (you recognize the finding types). Familiarity with ASVS section names is helpful but the mapping is guided.

## 6. Starter Environment
- `fixtures/sast-findings.json`, `sca-findings.json`, `dast-findings.json`: 6 findings across the three tools.
- `starter/findings-register.json`: one incomplete entry — extend it; don't be surprised it fails.
- `solution/`: a complete register + summary for comparison.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant F as Fixtures (sast/sca/dast)
    participant R as findings-register.json
    participant A as ASVS map
    participant G as Gate
    F-->>Dev: 6 raw findings
    Dev->>R: cover each id exactly once
    Dev->>A: weakness class → Vx.y.z
    Dev->>R: decision + justification + evidence
    R->>G: coverage + mapping + audit rules
    G-->>Dev: defensible triage or FAIL
```
A finding without a disposition is worse than no scan: it proves you knew and did nothing. ASVS gives each disposition a verifiable anchor — "fixed per V5.3.3" is checkable; "fixed XSS" is not. The decision taxonomy matters: `fix` removes the cause, `mitigate` reduces exploitability, `accept`/`exception` accept residual risk and therefore demand written justification (same rule as L02-04's exception register).

> **Deck variant (lab 03.4):** this lab implements the deck's "Triage et correspondance ASVS" (2 h) — `evidence/03.3-triage.md` in the deck equals `practice/triage-summary.md` here.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize the register

- **Working directory:** repository root
- **Target file:** `labs/L03-04-findings-triage-asvs/practice/findings-register.json` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L03-04 2>/dev/null || git switch practice/L03-04   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice"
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


Create `practice/findings-register.json` — copy this code:

```json
{
  "register": "securebank findings triage",
  "findings": [
    {
      "id": "SAST-001",
      "source": "sast",
      "severity": "HIGH",
      "asvs": "",
      "decision": "accept",
      "justification": "",
      "evidence": ""
    }
  ]
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-register.json"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-register.json")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/starter/findings-register.json" "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-register.json"
```

</details>

```bash
for f in "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/fixtures/*.json"; do
  echo "== $f"; python3 -c "import json,sys; [print(' ', x['id'], x['severity'], '-', x['title']) for x in json.load(open('$f'))['findings']]"
done | tee "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-review.txt"
```

### Task 2 — Cover every fixture finding exactly once

- **Target file:** `practice/findings-register.json`

All 6 fixture ids must appear in the register — none missing, none invented. Dropping a finding is how scanners' warnings die silently; inventing one poisons the audit trail.

### Task 3 — Map each finding to ASVS and a decision

- **Target file:** `practice/findings-register.json`

Per entry set: `source` (`sast`/`sca`/`dast`), `asvs` (format `Vx[.y[.z]]`, e.g. `V5.3.3` output encoding, `V5.3.4` SQL injection, `V14.2.1` dependency hygiene, `V14.4.3` security headers), `decision` (`fix`/`mitigate`/`accept`/`exception`), `evidence` (the file/command proving the disposition).

<details>
<summary>Choosing an ASVS requirement</summary>

Look up the finding's *weakness class*, not its tool severity: injection/XSS → V5.3.x, vulnerable components → V14.2.x, missing security headers → V14.4.x. Section-level ids like `V5.3` are accepted when a specific control isn't obvious.

</details>

### Task 4 — Justify any accept/exception decision

- **Target file:** `practice/findings-register.json`

Entries with `decision` `accept` or `exception` require `justification` >= 20 chars — the same audit rule as L02-04. Fix/mitigate entries don't need it; their `evidence` is the proof.

### Task 5 — Write the triage summary

- **Target file:** `practice/triage-summary.md` (create)

Summarize dispositions grouped by severity, citing the ASVS requirement for each — the document a reviewer reads before opening the register.

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/validation/verify.py" --target practice | tee "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why does the grader reject an invented finding id?
2. What distinguishes `mitigate` from `exception`?

## 10. BREAK — Controlled Failure

**Step 1 — Back up the register, then drop one finding:**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-register.json" /tmp/register.bak.json
python3 - <<'PY'
import json,pathlib,subprocess
root=subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip()
p=pathlib.Path(root)/"labs/L03-04-findings-triage-asvs/practice/findings-register.json"
d=json.loads(p.read_text()); d["findings"]=d["findings"][:-1]
p.write_text(json.dumps(d,indent=2))
PY
```

**Step 2 — Run the grader — coverage must fail:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/validation/verify.py" --target practice
```

Expected: `[FAIL] Task 2`.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the dropped entry from the backup:**

```bash
cp /tmp/register.bak.json "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-register.json"
```

**Step 2 — Re-run and confirm 5/5:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/validation/verify.py" --target practice
```

Expected: `LAB SCORE: 5/5 PASS`. Optional second break: set one entry's `asvs` to free text (e.g. `"xss"`) and watch Task 3 fail — the schema is what makes dispositions machine-checkable.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why is coverage-checking (no missing *and* no invented) the integrity property of a triage register? Why does an ASVS anchor make a disposition verifiable while "fixed" alone doesn't?

## 13. CHALLENGE — Independent Engineering
Regenerate the register from *real* scanner output: run Semgrep on L03-01's fixture and pip-audit on L03-02's, write a small normalizer script mapping their JSON into this register's schema.

## 14. SOLUTION — Reference Implementation
`solution/findings-register.json` and `solution/triage-summary.md` show compliant dispositions. ASVS mappings can differ defensibly — the grader checks format and completeness, not the chosen control.

## 15. CLEANUP
```bash
rm -f "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-review.txt"
# keep practice/ artifacts as your lab evidence
```

## 16. Evidence Checklist
- [ ] `practice/findings-register.json` — all 6 findings, ASVS-mapped, decisions + evidence
- [ ] `practice/triage-summary.md` — per-severity dispositions citing ASVS
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *Task 2 "invented" ids*: ids must match fixtures exactly (`SAST-001`, not `sast-1`).
- *Task 3 rejects your ASVS id*: format is `V` + digits + optional `.dotted` parts — `V5`, `V5.3`, `V5.3.3` all valid; `5.3.3` or `xss` are not.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/5), `solution/` passes 5/5, `starter/` fails (1/5). VM run: **NOT RUN** — no external tools required, pure-Python artifacts.

## Definition of Done
All 6 findings normalized; every entry ASVS-mapped with a decision and evidence; risk-accepting entries justified; summary written; grader 5/5.
