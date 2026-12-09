# L03-03 — Dynamic Application Security Testing with OWASP ZAP

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · Practitioner · 120 minutes

## 1. Business Scenario
SecureBank needs runtime security feedback against its transaction API before release. Testing must be isolated, authorized and repeatable.

> **Release project — Phase 3/5 — Application security testing.** Static checks can't see runtime behavior: run a real ZAP passive baseline against the live vulnerable server, add headers + escaping, retest. **In:** `fixtures/server.py`. **Out:** hardened `practice/server.py` + before/after ZAP scans — the DAST evidence the capstone requires. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Start the intentionally vulnerable local API, run a passive ZAP baseline and a controlled active ZAP scan, interpret and remediate findings, repeat both scans, then prove the retest and cleanup.

> **You will produce:** `practice/server.py` (remediated server), `practice/zap-before.json` + `practice/zap-after.json` (passive baseline evidence), `practice/zap-active-before.json` + `practice/zap-active-after.json` (active scan evidence), and `practice/validation-evidence.txt` (grader output).

> **Depends on:** L02-01 (image pinning discipline). Feeds: this passive-scan loop is the same pattern the L05-02 capstone runs against its ephemeral target.

## 3. Learning Objectives
- Explain DAST coverage and passive-scan limitations.
- Isolate a vulnerable target to loopback.
- Run a pinned ZAP baseline and interpret alerts.
- Remediate a response-header issue and verify the change safely.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  App[SecureBank vulnerable API :8088] -->|loopback only| ZAP[OWASP ZAP passive baseline]
  ZAP --> Report[JSON / HTML report]
  Report --> Gate[Finding policy]
  Gate -->|block / investigate| Dev[Remediation]
  Dev --> App
```
The only target is the disposable local SecureBank application. ZAP and the application must share a controlled network path; no public, client or production endpoint is permitted.

## 5. Prerequisites
Python 3.12+, Docker Engine or Docker Desktop, pinned ZAP stable image digest documented below, curl, and permission to bind localhost port 8088. Active scanning is permitted only against this disposable loopback fixture; never scan external, client or production systems.

## 6. Starter Environment
- `app/vulnerable_server.py`: intentionally vulnerable API bound to `127.0.0.1:8088`.
- Create a local `reports/` directory.
- The app is a synthetic training fixture, never a production template.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant Z as OWASP ZAP
    participant App as Running app :8088
    participant R as Alert report
    Dev->>Z: zap-baseline.py (passive)
    Z->>App: spider + passive analysis
    App-->>Z: HTTP responses (headers, cookies, content)
    Dev->>Z: zap-full-scan.py (active, authorized fixture only)
    Z->>App: controlled test payloads
    App-->>Z: test responses
    Z-->>R: separate passive / active findings
    R-->>Dev: validate → remediate → retest
```
DAST observes a running application from the outside. The passive baseline identifies selected response/configuration issues; the active scan sends test payloads and can identify exploitable behaviors such as reflected XSS. Neither scan proves the absence of vulnerabilities or replaces code review, SAST, SCA or manual validation.

> **Scan modes in this lab:** the required passive baseline (`zap-baseline.py`) checks discovered responses without sending attack payloads. The active scan (`zap-full-scan.py`) is a separate, explicitly authorized exercise against this disposable localhost fixture; it sends test payloads and may change application state. Keep its reports separate from baseline reports and never run it against production, client or third-party targets.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Copy target server to `practice/server.py` and run baseline ZAP scan

- **Working directory:** repository root
- **Target file:** `labs/L03-03-dast-zap/practice/server.py` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L03-03 2>/dev/null || git switch practice/L03-03   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice" reports
cp "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/app/vulnerable_server.py" "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/server.py"
python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/server.py" &
curl -i http://127.0.0.1:8088/health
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


Run the pinned ZAP **passive baseline** against the profile endpoint (Linux). The root path `/` returns 404, so scanning the bare host only exercises error pages — the meaningful before/after comparison needs the `200 OK` `/profile` response. Reports are written into `practice/` so the deliverables stay together:

```bash
docker pull ghcr.io/zaproxy/zaproxy:stable
ZAP_IMG="$(docker inspect --format='{{index .RepoDigests 0}}' ghcr.io/zaproxy/zaproxy:stable)"   # mutable tag → immutable digest (L02-01 pinning discipline)
docker run --rm --network host -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-baseline.py -t "http://127.0.0.1:8088/profile?name=test" -J zap-before.json -I
```

Expected result: `WARN-NEW` alerts can include missing CSP, `X-Content-Type-Options` and anti-clickjacking headers. The passive baseline does **not** prove or disprove reflected XSS. Confirm the vulnerable reflection manually with curl, then use the separate active scan below to test for XSS:

```bash
curl -sG --data-urlencode 'name=<script>alert(1)</script>' \
  http://127.0.0.1:8088/profile
# Vulnerable output contains the raw, unescaped <script> element.
```

**Active scan — vulnerable state (run before Task 2 remediation):**

```bash
docker run --rm --network host \
  -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-full-scan.py \
  -t "http://127.0.0.1:8088/profile?name=test" \
  -J zap-active-before.json \
  -r zap-active-before.html
```

Review `zap-active-before.json` for Reflected XSS (typically plugin ID `40012`). Detection depends on scan policy, parameter discovery and rule coverage; absence of an alert is not proof that the code is safe. Keep active and passive reports separate.

For Docker Desktop, use an isolated Docker network or documented host gateway while keeping the loopback-only target restriction.

### Task 2 — Remediate reflected XSS and missing security headers in `practice/server.py`

- **Target file:** `labs/L03-03-dast-zap/practice/server.py` (edit)
- **Goal:**
  1. Keep `HTTPServer(("127.0.0.1", 8088), Handler)`.
  2. Escape `name` with `html.escape(name, quote=True)`.
  3. Add `X-Content-Type-Options: nosniff` and `X-Frame-Options: DENY` (or `Content-Security-Policy`) headers before `self.end_headers()`.
  4. Restart `practice/server.py`, verify escaping and headers with curl, then rerun the passive baseline to `zap-after.json` and the active scan to `zap-active-after.json`.

<details>
<summary>Hint — Verifying headers without ZAP</summary>

`curl -sI "http://127.0.0.1:8088/profile?name=alice"` immediately shows whether `X-Content-Type-Options` and `X-Frame-Options` are returned.

</details>

**Passive retest after remediation:**

```bash
docker run --rm --network host \
  -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-baseline.py \
  -t "http://127.0.0.1:8088/profile?name=test" \
  -J zap-after.json -I
```

**Active retest after remediation (same authorized local target and scan mode):**

```bash
docker run --rm --network host \
  -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-full-scan.py \
  -t "http://127.0.0.1:8088/profile?name=test" \
  -J zap-active-after.json \
  -r zap-active-after.html
```

Compare `zap-before.json` with `zap-after.json` for passive findings, and `zap-active-before.json` with `zap-active-after.json` for active findings. The expected outcome is that the reflected-XSS alert (if confirmed before remediation) is no longer present after contextual output encoding, and the two remediated header alerts disappear. Investigate residual alerts; a clean report is not proof of security.

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why must the scan target `/profile?name=test` rather than just `/`?
2. A passive scan reports zero alerts — what does that *not* prove about the app?

Run the local grader against `practice/server.py`:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — practice/server.py compiles and stays bound to 127.0.0.1
[PASS] Task 2 — practice/server.py escapes reflected input with html.escape
[PASS] Task 2 — practice/server.py sends baseline security headers
LAB SCORE: 3/3 PASS
```

Capture ZAP image digest/version, target URL, UTC time, before/after reports, policy decision and SHA-256. Confirm only the local fixture was contacted.

## 10. BREAK — Controlled Failure

**Step 1 — Start the *vulnerable* baseline server and confirm the reflected XSS:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/app/vulnerable_server.py" &
sleep 1
curl -sG --data-urlencode 'name=<script>alert(1)</script>' http://127.0.0.1:8088/profile | grep -o '<script>alert'   # reflected unescaped
```

**Step 2 — Run the ZAP baseline against it, then stop the server:**

```bash
docker run --rm --network host -v "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-baseline.py -t "http://127.0.0.1:8088/profile?name=test" -J zap-before.json 2>&1 | tail -4
kill %1 2>/dev/null
```

Expected: unescaped `<script>` reflected; the passive baseline reports applicable response/header warnings. The separate active scan may report reflected XSS (rule 40012). Do not change the target boundary — the fixture binds to loopback only.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Remediate `practice/server.py`** — inspect the exact response and alert evidence, identify the missing controls (headers + `html.escape`).

**Step 2 — Restart the fixed server fully detached and verify escaping + headers:**

```bash
nohup python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/server.py" >/tmp/zap-server.log 2>&1 &
sleep 1
curl -s "http://127.0.0.1:8088/profile?name=<script>alert(1)</script>" | grep -o "alert(1)"   # escaped now
curl -si http://127.0.0.1:8088/profile?name=test | grep -iE "x-content-type|content-security"
```

**Step 3 — Rerun the ZAP baseline and compare before/after:**

```bash
docker run --rm --network host -v "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-baseline.py -t "http://127.0.0.1:8088/profile?name=test" -J zap-after.json 2>&1 | tail -4
```

Compare passive before/after reports and active before/after reports separately. Confirm the XSS alert (40012), if present before remediation, is absent after remediation; confirm remediated header alerts are absent; investigate residual findings. Confirm the target still binds only to loopback.

## 12. EXPLAIN — Engineering Reasoning
Explain why passive scanning is not exhaustive, why an alert needs validation, why a clean report is not proof of security, and why network isolation differs between Linux Docker Engine and Docker Desktop.

## 13. CHALLENGE — Independent Engineering
Produce a retest report with scanner image digest, target, date, findings before/after, remediation commit, report hashes, residual findings and explicit proof that no external target was scanned.

## 14. SOLUTION — Reference Implementation
The reference application is `app/vulnerable_server.py`; the instructor remediation adds appropriate security headers and contextual output encoding. Learners must complete the independent challenge before consulting the fix.

## 15. CLEANUP
Stop the API with Ctrl+C, remove the ZAP container and temporary reports after sanitizing evidence, and confirm port 8088 is no longer listening.

## 16. Evidence Checklist
- [ ] Exact commit, OS/build and Docker/ZAP versions recorded.
- [ ] Application bind address verified as 127.0.0.1.
- [ ] ZAP image digest and target URL recorded.
- [ ] Passive scan report and policy decision captured.
- [ ] Controlled failure, remediation and retest documented.
- [ ] No external target was scanned.
- [ ] Port/container cleanup verified and evidence hashed.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| ZAP cannot reach target | Container logs and curl output | Docker Desktop host-loopback mismatch | Use isolated network/host gateway and test reachability |
| Port 8088 occupied | Listener/process output | Stale server process | Stop the prior process; do not bind publicly |
| Empty report | ZAP log and target health | Wrong target path or app not ready | Check /health before scanning |
| Unexpected high-risk finding | Alert evidence and policy JSON | Real fixture behavior or scanner change | Validate manually; do not weaken policy blindly |
| `no space left on device` / `curl: (23)` during `docker pull` | `df -h /`, `docker system df` | VM disk saturated by accumulated images/layers (ZAP ≈ 2 GB) | `rm -rf ~/.cache/pip` + `docker system prune -f` + `sudo apt-get clean`; still short → `docker image prune -a -f` (running stacks spared); still short → `sudo lvextend -l +100%FREE /dev/mapper/ubuntu--vg-ubuntu--lv && sudo resize2fs …` if `sudo vgs` shows `VFree`; never add `--volumes` (keeps Vault/Postgres data) |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Run the complete learner path on both snapshots, prove loopback-only binding, Docker Desktop network reachability, passive scan, positive/negative finding gate, remediation, retest, port/container cleanup and hashed evidence. Do not claim Windows/WSL2 coverage from a Windows runner that did not execute WSL2 and Docker Desktop.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L03-03/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done
The passive scan is safely scoped, findings are interpreted and remediated, the retest is reproducible, external targets remain untouched and cleanup is verified.
