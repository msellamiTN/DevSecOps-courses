# L00-02 — SecureBank Software Delivery Threat Modeling

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Foundation · **Duration:** 60–90 minutes (to be measured)

## 1. Business Scenario

SecureBank is delivering a transaction API through source control, CI, an artifact registry and Kubernetes. Before implementing security controls, the team must identify what it protects, where trust changes and how attackers could cross those boundaries.

> **Release project — Phase 0/5 — Foundations.** Before building defenses the team must agree on what it defends and against whom: model the SecureBank delivery pipeline itself. **In:** the release story. **Out:** `threat-model.json` (validator-checked) — the justification for every control in Phases 1-5. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Create a structured STRIDE threat model, connect every threat to assets and trust boundaries, calculate risk consistently, assign control owners and explain residual risk.

> **You will produce:** `practice/threat-model.json` (validated STRIDE model), plus recorded gate and grader output showing accept and reject paths.

## 3. Learning Objectives

- Identify assets, classifications, data flows and trust boundaries.
- Apply the six STRIDE threat categories without confusing threats with vulnerabilities.
- Score impact and likelihood using a declared 1–5 scale.
- Connect mitigations to specific threats and assign accountable owners.
- Validate a threat model as machine-readable engineering evidence.

## 4. System under analysis

```mermaid
flowchart LR
  PR[Contributor pull request] --> CI[GitHub Actions CI]
  CI --> REG[Container registry]
  REG --> SIGN[Signing and provenance]
  SIGN --> PROM[Promotion gateway]
  PROM --> K8S[Kubernetes API]
  K8S --> API[SecureBank API]
  API --> DB[(Transaction data)]
```

Trust boundaries exist between untrusted contributor input and protected workflows, build identity and registry, and the promotion receiver and Kubernetes API.

## 5. Prerequisites

- L00-01 workstation readiness.
- Basic GitHub Actions and software delivery lifecycle knowledge.
- Python 3.12 for the validator.

## 6. Starter Environment

Initialize a practice branch and inspect the starter files:

```bash
R="$(git rev-parse --show-toplevel)"   # anchor: works from any directory inside the repo
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L00-02 2>/dev/null || git switch practice/L00-02   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$R/labs/L00-02-threat-modeling/practice"
cd "$R/labs/L00-02-threat-modeling/practice"   # stay here for the whole lab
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


Files:
- `starter/threat-model.template.json` — learner model template.
- `practice/threat-model.json` — your editable threat model.
- `challenge/README.md` — independent extension task.
- `fixtures/securebank-threat-model.json` — reference model (inspect only after passing `verify.py`).
- `fixtures/incomplete-threat-model.json` — intentionally defective model for BREAK/FIX.
- `scripts/module-00/threat_model_gate.py` — machine-readable validation gate.
- `validation/verify.py` — automated local self-grader.

## 7. LEARN — STRIDE and risk

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Dev Team
    participant M as threat-model.json
    participant G as Gate (STRIDE)
    participant R as verify.py
    Dev->>M: assets + boundaries + flows + threats
    M->>G: validate (refs + risk = impact × likelihood)
    alt defect
        G-->>Dev: FLOW-002 / THREAT-003 FAIL
        Dev->>M: fix refs
        M->>G: re-validate
    end
    G-->>R: PASS
    R-->>Dev: LAB SCORE 4/4
```

STRIDE categories are Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service and Elevation of Privilege. A threat scenario describes an attacker goal and a path through a trust boundary. A mitigation is a control; a residual risk is what remains after the control.

Risk score is `impact × likelihood`, each scored 1–5. Ratings are Low (1–4), Medium (5–9), High (10–16) and Critical (17–25). The score supports prioritization; it is not a probability or a substitute for expert judgment.

> **Deck variant (lab 00.4):** the deck also requires an **ADR-001** recording the security decision your threat model motivates (e.g. "secrets are fetched at runtime from Vault, never embedded"). After your model validates, write a short `practice/ADR-001.md` — context, decision, consequences — as the architecture-decision habit the rest of the course builds on.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Set system scope, assets, and trust boundaries

- **Working directory:** `labs/L00-02-threat-modeling/practice`
- **Target file:** `labs/L00-02-threat-modeling/practice/threat-model.json` (edit)
- **Goal:** Replace empty strings with `SecureBank Delivery Pipeline`, >= 2 classified `assets` (`A1`, `A2`, ...), and >= 2 `trust_boundaries` (`TB1`, `TB2`, ...).

Create `threat-model.json` — paste this template, save, then fill the placeholders step by step below:

```json
{
  "system_name": "",
  "scope": "",
  "assets": [
    { "id": "A1", "name": "", "classification": "Public|Internal|Confidential|Restricted" }
  ],
  "trust_boundaries": [
    { "id": "TB1", "description": "", "crossing": "" }
  ],
  "data_flows": [
    { "source": "A1", "destination": "A2", "data": "", "protocol": "" }
  ],
  "threats": [
    {
      "id": "T1",
      "stride": "Spoofing|Tampering|Repudiation|Information Disclosure|Denial of Service|Elevation of Privilege",
      "scenario": "",
      "asset_refs": ["A1"],
      "boundary_refs": ["TB1"],
      "impact": 1,
      "likelihood": 1,
      "risk_score": 1,
      "risk_rating": "Low",
      "mitigations": [""],
      "owner": "",
      "residual_risk": ""
    }
  ]
}
```

```bash
code threat-model.json   # VS Code: paste → Ctrl+S (or: nano threat-model.json)
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made template instead of pasting</summary>

`starter/threat-model.template.json` is the same file plus a `_instructions` header you may delete:

```bash
cp ../starter/threat-model.template.json threat-model.json
```

</details>

The template ships **placeholder** values — the grader fails until every one is replaced by real content. Work top to bottom (`code threat-model.json` again to edit):

**Step 1 — `system_name` and `scope`.** Name the system and describe its boundary in one sentence:

```json
"system_name": "SecureBank Delivery Pipeline",
"scope": "CI/CD pipeline that builds, scans, and deploys the SecureBank web app to production",
```

**Step 2 — `assets` (need >= 2).** The template has one asset `A1`. Fill its `name` and pick a `classification` from `Public|Internal|Confidential|Restricted`, then **copy the whole `{...}` block** to create `A2`:

```json
"assets": [
  { "id": "A1", "name": "Source code repository", "classification": "Confidential" },
  { "id": "A2", "name": "Production deployment credentials", "classification": "Restricted" },
  { "id": "A3", "name": "Deployable build artifact", "classification": "Internal" }
],
```

**Step 3 — `trust_boundaries` (need >= 2).** Same pattern — fill `TB1` then duplicate for `TB2`. `description` says where the boundary sits; `crossing` says how data crosses it:

```json
"trust_boundaries": [
  { "id": "TB1", "description": "Developer workstation to central git server", "crossing": "HTTPS push over corporate network" },
  { "id": "TB2", "description": "CI runner to production cluster", "crossing": "API calls authenticated with deploy credentials" }
],
```

**Step 4 — Verify Task 1.** Confirm valid JSON syntax (a trailing comma or missing brace fails silently in editors without a JSON linter):

```bash
python3 -m json.tool "$(git rev-parse --show-toplevel)/labs/L00-02-threat-modeling/practice/threat-model.json" >/dev/null && echo "JSON: VALID"
```

Expected output:

```text
JSON: VALID
```

### Task 2 — Map data flows and STRIDE threats

- **Target file:** `labs/L00-02-threat-modeling/practice/threat-model.json` (edit)
- **Goal:** Add `data_flows` referencing your asset IDs, and >= 2 `threats` across at least 2 distinct STRIDE categories, each with valid `asset_refs`, `boundary_refs`, `impact` (1–5), `likelihood` (1–5), consistent `risk_score = impact * likelihood`, `risk_rating`, concrete `mitigations`, `owner`, and `residual_risk`.

**Step 1 — `data_flows` (need >= 1, aim for 2).** Each flow names `source` and `destination` — **both must be declared asset IDs** (`A1`, `A2`, `A3`, ...); boundary IDs (`TB1`, ...) are rejected with `FLOW-002`. Boundaries describe *where* trust changes; flows describe *which assets* exchange data — a flow's `data`/`protocol` can mention the boundary it crosses. Add a third asset if your flow needs a destination:

```json
"data_flows": [
  { "source": "A1", "destination": "A3", "data": "Source code commits built into artifact (crosses TB1)", "protocol": "HTTPS/SSH" },
  { "source": "A2", "destination": "A3", "data": "Deploy credentials used for artifact promotion (crosses TB2)", "protocol": "TLS API" }
],
```

**Step 2 — `threats` (need >= 2, different STRIDE categories).** Fill `T1` completely, then duplicate the block for `T2` with a **different** `stride`. Field by field:

| Field | What to write |
|---|---|
| `stride` | One of `Spoofing`, `Tampering`, `Repudiation`, `Information Disclosure`, `Denial of Service`, `Elevation of Privilege` — **exact spelling** |
| `scenario` | One sentence: attacker goal + path through a boundary |
| `asset_refs` / `boundary_refs` | Lists of IDs declared above, e.g. `["A1"]`, `["TB1"]` — unknown IDs are rejected |
| `impact` / `likelihood` | Integers 1–5 |
| `risk_score` | **Must equal** `impact * likelihood` exactly |
| `risk_rating` | **Must match** the score: see hint below |
| `mitigations` | >= 1 concrete control, e.g. `"Enforce signed commits"` — not `"be careful"` |
| `owner` / `residual_risk` | Accountable role + what risk remains after mitigation |

<details>
<summary>Hint — Risk rating thresholds</summary>

`1–4` = `Low`, `5–9` = `Medium`, `10–16` = `High`, `17–25` = `Critical`. Any mismatch causes `threat_model_gate.py` to fail.

</details>

Example shape for `T1` (write your own scenario — this is a skeleton, not the answer):

```json
{
  "id": "T1",
  "stride": "Tampering",
  "scenario": "Attacker injects a malicious commit to ship a backdoored build",
  "asset_refs": ["A1"],
  "boundary_refs": ["TB1"],
  "impact": 5, "likelihood": 3, "risk_score": 15, "risk_rating": "High",
  "mitigations": ["Enforce signed commits and required review"],
  "owner": "DevSecOps lead",
  "residual_risk": "Compromised signing key remains possible; audit logs monitored"
}
```

**Step 3 — Verify Task 2.** Run the module gate — it prints each remaining finding with its exact `location`:

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-00/threat_model_gate.py" \
  --model "$(git rev-parse --show-toplevel)/labs/L00-02-threat-modeling/practice/threat-model.json"
```

Expected output once complete:

```json
{
  "finding_count": 0,
  "findings": [],
  "status": "PASS"
}
```

If `status` is `FAIL`, each finding tells you the field to fix — e.g. `"location": "threats[0].stride"` means the first threat's `stride` value is not one of the six categories. Fix, save, re-run.

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. What is the difference between a *threat* and a *vulnerability* in this model?
2. Why must every `asset_refs`/`boundary_refs` value resolve to a declared ID rather than free text?

Run both the repository gate and the local lab grader against `practice/threat-model.json`:

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/scripts/module-00/threat_model_gate.py" \
  --model "$R/labs/L00-02-threat-modeling/practice/threat-model.json"

python3 "$R/labs/L00-02-threat-modeling/validation/verify.py" --target "$R/labs/L00-02-threat-modeling/practice" \
  | tee "$R/labs/L00-02-threat-modeling/practice/validation-evidence.txt"
```

Expected output **once Tasks 1–2 are complete**:

```text
[PASS] Task 1 — threat-model.json exists
[PASS] Task 2 — at least 2 assets and 2 trust boundaries defined
[PASS] Task 3 — at least 2 distinct STRIDE threat categories covered
[PASS] Task 4 — threat_model_gate.py passes
LAB SCORE: 4/4 PASS
```

<details open>
<summary>If you see `[FAIL]` lines here</summary>

Your model is not finished — that is normal mid-lab. The gate prints a `findings` list whose `location` fields (`threats[0].stride`, `assets[0]`, ...) name exactly which field still needs content. Return to Tasks 1–2, fill, save, re-run.

</details>

Validate the incomplete example to verify negative detection (must exit 1):

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-00/threat_model_gate.py" \
  --model "$(git rev-parse --show-toplevel)/labs/L00-02-threat-modeling/fixtures/incomplete-threat-model.json"
```

## 10. BREAK — Controlled Failure

**Prerequisite:** your `practice/threat-model.json` must already pass the gate (`"status": "PASS"`). The expected outputs below assume a complete model — breaking an empty template produces different findings than documented.

Work on a **copy** so your real model stays intact:

```bash
cp "$(git rev-parse --show-toplevel)/labs/L00-02-threat-modeling/practice/threat-model.json" /tmp/broken-model.json
```

Then introduce exactly one defect in `/tmp/broken-model.json` and re-run the gate:

```bash
# Option 1 — change a threat's asset_refs entry to "A999" (unknown asset)
# Option 2 — change a "stride" value to "Malware" (outside STRIDE)
# Option 3 — set risk_score so it no longer equals impact * likelihood

python3 "$(git rev-parse --show-toplevel)/scripts/module-00/threat_model_gate.py" --model /tmp/broken-model.json; echo "exit=$?"
```

Expected: the gate prints the specific rejection reason and `exit=1`. Try each defect independently — one break at a time teaches more than three at once.

## 11. FIX — Diagnosis

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

Correct the defect in `/tmp/broken-model.json` (restore the real asset ID, valid STRIDE category, or consistent `impact * likelihood = risk_score`). **Run these in order** — the second command only passes if the first does:

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-00/threat_model_gate.py" --model /tmp/broken-model.json   # expect: PASS
python3 "$(git rev-parse --show-toplevel)/scripts/module-00/threat_model_gate.py" \
  --model "$(git rev-parse --show-toplevel)/labs/L00-02-threat-modeling/practice/threat-model.json"             # your real model still passes
```

## 12. EXPLAIN — Engineering Reasoning

Explain why a control may mitigate more than one threat, why a high-risk threat can remain after mitigation, and why an unowned mitigation is not an operational control.

## 13. CHALLENGE — Independent Engineering

Add threats for repudiation, information disclosure, denial of service and elevation of privilege. Explain whether each scenario is applicable, what evidence would demonstrate the control, and which risks require architectural decisions rather than code fixes.

## 14. SOLUTION — Reference Model

The SecureBank fixture is an illustrative reference model. It is not a complete assessment of a real banking system. Learners must adapt scope, assets and threat scenarios to the actual architecture under analysis.

## 15. CLEANUP

No cloud resources, credentials or external targets are used. Remove temporary model variants and reports.

## 16. Evidence Checklist

- [ ] Asset inventory and classifications.
- [ ] Trust boundaries and data flows.
- [ ] STRIDE threats with unique IDs.
- [ ] Each threat references known assets and boundaries.
- [ ] Mitigations and accountable owners.
- [ ] Risk score and rating consistent.
- [ ] Residual risk recorded.
- [ ] Incomplete model rejected and corrected model accepted.

## 17. Troubleshooting

| Finding | Meaning | Remediation |
|---|---|---|
| Unknown asset reference | Threat references an undefined asset | Add the asset or correct the ID |
| Unknown boundary reference | Threat is not tied to a trust crossing | Define the boundary and reference it |
| Invalid STRIDE | Category is outside the STRIDE taxonomy | Select the applicable category |
| Risk score mismatch | Score differs from impact × likelihood | Recalculate and map the rating |
| Missing mitigation/owner | Risk has no actionable treatment owner | Add a concrete control and accountable role |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** [Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681) executed positive/negative threat-model fixtures and regression tests on Ubuntu 24.04, verified evidence hashes and uploaded sanitized evidence.

**G3 — clean workstation matrix: NOT RUN.** On both WS-LINUX-2404 and WS-WIN11-WSL2 snapshots, install/use the declared Python 3.12 environment, run the threat-model validator against the valid SecureBank model and intentionally incomplete model, verify the expected accept/reject outcomes, run the regression tests and hash the sanitized reports. Capture OS/build, architecture, Python version, exact commit, snapshot ID, commands, exit codes and cleanup. Windows PowerShell may invoke Python directly; no WSL2 behavior should be inferred unless the lab is executed inside WSL2.

The GitHub-hosted workflow is G2 evidence only. Until both clean workstation profiles pass and evidence is retained, keep the lab BUILDING.
### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 4/4 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L00-02/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

**WS-WIN11-HYPERV-VAGRANT (M2i formateur host, Vagrant `devsec` guest, Ubuntu 24.04): PASS — grader 4/4 PASS on commit `de2f13a`.** Verbatim learner path on `practice/L00-02`: template → filled `practice/threat-model.json` (3 assets, 2 boundaries, 2 flows, 2 STRIDE threats), `python3 -m json.tool` VALID, `threat_model_gate.py` `"status": "PASS"`, `verify.py --target <abs practice>` → `LAB SCORE: 4/4 PASS` (captured to `validation-evidence.txt`), negative fixture rejected (`THREAT-008` etc.), BREAK `"Tampering"→"Malware"` → `THREAT-003` FAIL, FIX → PASS. Defect found and fixed during run: README's `data_flows` example referenced a boundary ID (`destination: "TB1"`) which the gate rejects with `FLOW-002` — corrected to asset-endpoint example.

## Definition of Done

The learner produces a complete threat model, demonstrates that the validator rejects inconsistent or untraceable threats, explains control placement and residual risk, and submits the validated model.
