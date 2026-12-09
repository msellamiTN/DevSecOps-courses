# L03-01 — Source Code Security Testing with Semgrep

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank's transaction API is reviewed before release. The team needs repeatable source-level detection and remediation evidence without treating scanner output as proof of exploitability.

> **Release project — Phase 3/5 — Application security testing.** The artifact's code is tested statically: write a Semgrep rule that catches the f-string HTML sink, then prove the fix retests clean. **In:** `fixtures/app.py` (XSS sink). **Out:** `practice/app.py` + a custom rule — SAST evidence for the capstone. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Detect unsafe source patterns, explain the data flow, remediate them and prove that the fixed implementation no longer triggers the training rules.

> **You will produce:** `practice/app.py` (remediated, escaped output), `practice/python-security.yml` (>= 2 rules), `practice/validation-evidence.txt` (grader output).

> **Depends on:** none (first lab). Feeds: the same SAST gate runs in CI and in the L05-01 pipeline policy.

## 3. Learning Objectives
- Explain SAST scope, source/sink and rule confidence.
- Run Semgrep against positive and negative fixtures.
- Triage false positives and document exploit preconditions.
- Remediate a finding and produce a reproducible retest record.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Dev[Developer workspace] -->|untrusted source changes| Repo[Reviewed source repository]
  Repo -->|read-only checkout| Scan[Semgrep rule engine]
  Scan --> Findings[Finding report]
  Findings --> Gate[Fail-closed finding policy]
  Gate -->|pass| Review[Human code review]
  Gate -->|block| Fix[Remediation]
  Fix --> Scan
```
The source repository is untrusted input to the scanner. Reports may contain source excerpts; sanitize them before sharing.

## 5. Prerequisites
Python 3.12+, Git, Semgrep CLI 1.188.0 (CI reference), shell or PowerShell, and a repository checkout. No elevated privileges or external target are required.

Semgrep missing? Do NOT use `snap` (unofficial package, pulls all of snapd) — the repo ships a pinned venv installer:

```bash
bash "$(git rev-parse --show-toplevel)/env/vagrant/scripts/installer.sh" sast   # creates ~/venv-semgrep with semgrep==1.118.0
export PATH="$HOME/venv-semgrep/bin:$PATH"                                      # the bare `semgrep` commands below need this
```

## 6. Starter Environment
- `fixtures/vulnerable_app.py`: intentionally unsafe patterns.
- `fixtures/fixed_app.py`: remediation reference.
- `rules/python-security.yml`: local training rules.
- Keep generated reports outside tracked source unless sanitized.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant Src as Source code
    participant SG as Semgrep + rules
    participant F as Findings (SARIF)
    Dev->>SG: semgrep --config <rules> <target>
    SG->>Src: pattern + taint analysis
    Src-->>SG: matches by rule id
    SG-->>F: severity-tagged findings
    F-->>Dev: file:line + rule → fix or justify
```
SAST inspects source without executing the application. A match is a lead for review, not a confirmed exploitable vulnerability. Rule precision depends on syntax, language support, context and coverage.

### Local rules vs Registry rule packs

This lab scans with a **local** `python-security.yml` — hermetic and deterministic (no network, pinned behavior). The other `--config` source is the **Semgrep Registry**: curated packs under `p/<name>`:

| Rule pack | Scope |
|---|---|
| `p/default` | General security + code quality |
| `p/security-audit` | Deeper security audit |
| `p/owasp-top-ten` | OWASP Top 10 vulnerability classes |
| `p/cwe-top-25` | CWE Top 25 weaknesses |
| `p/python` / `p/javascript` | Language-specific rules |
| `p/secrets` | Hardcoded-secret detection |
| `p/sql-injection` | SQL-injection sinks |
| `p/terraform` | Terraform security analysis |

```bash
semgrep scan --config p/owasp-top-ten practice/app.py    # breadth, needs network
```

Registry configs send pseudonymous rule metrics to semgrep.dev — pass `--metrics=off` to disable (local-file configs emit none). Production pattern: pin a pack version or vendor its rules into the repo — never let a mutable registry config silently change your gate.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Copy fixtures to `practice/` and scan baseline

- **Working directory:** repository root
- **Target files:** `labs/L03-01-sast-semgrep/practice/app.py`, `practice/python-security.yml` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L03-01 2>/dev/null || git switch practice/L03-01   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice"
cp "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/fixtures/vulnerable_app.py" "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py"
cp "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules/python-security.yml" "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/python-security.yml"
semgrep scan --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/python-security.yml" "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py"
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


**Verify Task 1:** the scan reports exactly one `d2ai.python.unsafe-html-interpolation` finding against the copied vulnerable code. If you see `0 findings`, check that the config path and `paths.include` cover `practice/app.py`.

### Task 2 — Remediate `practice/app.py` with contextual HTML escaping

- **Target file:** `labs/L03-01-sast-semgrep/practice/app.py` (edit)
- **Goal:** Import `html` and escape `display_name` with `html.escape(display_name, quote=True)` before rendering HTML.

1. Edit `practice/app.py` so the untrusted value is escaped **inline** inside the f-string — the training rule only treats `escape(...)` calls as remediated (it cannot trace values through intermediate variables):

   ```python
   import html

   def render_profile(display_name: str) -> str:
       return f"<html><h1>{html.escape(display_name, quote=True)}</h1></html>"
   ```

2. Rescan `practice/app.py` and verify the CWE-79 finding is gone:

   ```bash
   semgrep scan --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/python-security.yml" \
     "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py" --json | python3 -c "import json,sys; print(len(json.load(sys.stdin)['results']), 'finding(s)')"
   ```

   Expected output: `0 finding(s)`.

   > **Rule precision note:** `safe_name = html.escape(...)` followed by `f"...{safe_name}..."` is still a valid fix in real code, but the naive regex cannot prove `safe_name` is escaped — it will keep matching. Inline `html.escape(...)` is what makes the finding disappear. This limitation is exactly the kind of false-positive behavior you analyze in EXPLAIN.

### Task 3 — Add a second Semgrep rule in `practice/python-security.yml`

- **Target file:** `labs/L03-01-sast-semgrep/practice/python-security.yml` (edit)
- **Goal:** Add a second rule (e.g. detecting `subprocess.run(..., shell=True)` or `eval(...)`) under `rules:` in your copied file. The starter `paths.include` already covers `**/app.py`, so your new rule must declare its own scope or share the include list.

<details>
<summary>Hint — Validating Python syntax before running Semgrep</summary>

Run `python3 -m py_compile `labs/L03-01-sast-semgrep/practice/app.py` to catch typos immediately.

</details>

### Task 4 — Compare with a Semgrep Registry pack *(optional, needs network)*

- **Target files:** `labs/L03-01-sast-semgrep/practice/registry-vulnerable.json`, `practice/registry-fixed.json` (create)
- **Goal:** Run a curated `p/*` pack on the same code and observe how its coverage differs from your local rule.

1. Scan the **vulnerable baseline** and your **remediated** file with the OWASP pack:

   ```bash
   semgrep scan --config p/owasp-top-ten --metrics=off \
     --json --output "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/registry-vulnerable.json" \
     "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/fixtures/vulnerable_app.py"

   semgrep scan --config p/owasp-top-ten --metrics=off \
     --json --output "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/registry-fixed.json" \
     "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py"
   ```

2. List the rule ids the pack fired, then diff local vs registry coverage:

   ```bash
   python3 -c "import json; print([r['check_id'] for r in json.load(open('practice/registry-vulnerable.json'))['results']])"
   ```

3. **Record in your evidence:** the pack may **not** flag the CWE-79 interpolation your local rule catches — generic packs target common sink/source shapes, not your app's specific pattern. That gap is the lesson: packs give breadth (hundreds of reviewed rules, zero authoring), local rules give precision on *your* codebase. A pipeline runs both: the pack as a baseline gate, the local file for org-specific patterns. And because `p/*` evolves between runs, pin/vendored versions belong in CI — your findings count must not drift because the registry changed.

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why does `html.escape(...)` inside the f-string satisfy the rule while a bare `{name}` does not?
2. What distinguishes a *finding* from an *exploitable vulnerability* in SAST?

Run the local grader against `practice/`:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — practice/app.py compiles and escapes HTML output
[PASS] Task 2 — practice/python-security.yml defines >= 2 Semgrep rules
LAB SCORE: 2/2 PASS
```

Also verify the baseline CI fixtures: `fixtures/vulnerable_app.py` triggers `d2ai.python.unsafe-html-interpolation` and `fixtures/fixed_app.py` returns zero findings.

## 10. BREAK — Controlled Failure

**Step 1 — Introduce a second unsafe sink in a copy** of your remediated file (do not alter the baseline evidence — work on the `/tmp` copy):

```bash
cp "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py" /tmp/app-broken.py
# reintroduce a raw interpolation, e.g. change escape(...) output back to {name}
sed -i 's/{html\.escape(/{/g' /tmp/app-broken.py 2>/dev/null || true
```

**Step 2 — Rescan the broken copy — the finding must reappear:**

```bash
~/venvs/semgrep-lab/bin/semgrep --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules" /tmp/app-broken.py 2>/dev/null || \
  python3 -m semgrep --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules" /tmp/app-broken.py
```

Expected: `python.unsafe-html-interpolation` fires again on the unescaped path.

## 11. FIX — Diagnosis and Remediation

Use **SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**.

**Step 1 — Correct the unsafe data flow** in the copy (contextual output encoding via `html.escape`, or parameterized access), then rerun the scan on it:

```bash
python3 -m semgrep --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules" /tmp/app-broken.py
```

Expected: 0 findings on the fixed copy.

**Step 2 — Confirm your real `practice/` still passes:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/validation/verify.py" --target practice
```

## 12. EXPLAIN — Engineering Reasoning
Explain what the rule detects, what it misses, how attacker-controlled input reaches a sink, why a finding may be false-positive, and why a clean scan is not proof of security.

## 13. CHALLENGE — Independent Engineering
Add a rule for unsafe subprocess invocation. Submit positive and negative fixtures, rule rationale, expected result, false-positive discussion and regression evidence. Do not copy the reference solution before completing the task.

## 14. SOLUTION — Reference Implementation
The instructor reference is `rules/python-security.yml` plus `fixtures/fixed_app.py`. Compare rule behavior and remediation rationale only after the independent challenge.

## 15. CLEANUP
Remove generated reports that contain source fragments, temporary virtual environments and challenge variants. Confirm no credentials or sensitive source data were added to Git.

## 16. Evidence Checklist
- [ ] Exact commit, OS, architecture and Semgrep version recorded.
- [ ] Vulnerable fixture detected with expected rule ID.
- [ ] Fixed fixture produces no target finding.
- [ ] Controlled failure and recovery documented.
- [ ] Remediation and retest evidence hashed.
- [ ] Reports sanitized and cleanup verified.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| No finding | Rule output and fixture diff | Rule path/config mismatch or pattern drift | Check config path and test a known positive fixture |
| Fixed fixture still matches | Match span and code context | Rule too broad or remediation incomplete | Refine rule or fix the actual source-to-sink path |
| Invalid YAML | Parser line/column | Indentation/schema error | Validate rule YAML before scanning |
| Report leaks source | JSON contains code excerpts | Raw report shared externally | Sanitize or retain privately |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** GitHub Actions CI evidence does not satisfy this workstation matrix. Execute the learner path on both snapshots, capture OS/build, architecture, commit, tool versions, commands, positive/negative results, cleanup and SHA-256 evidence. Record PASS/FAIL/BLOCKED/NOT RUN per platform; never infer Windows success from Linux CI.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 2/2 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L03-01/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done
Both fixtures behave as expected, the learner explains rule coverage and residual risk, the independent challenge is evidenced, reports are sanitized and cleanup is verified.
