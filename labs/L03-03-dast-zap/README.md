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
- `app/vulnerable_server.py`: intentionally vulnerable API bound to `127.0.0.1:8088` (baseline fixture).\n- `app/hardened_server.py`: corrected reference implementation; copy it to `practice/server.py` only after completing the remediation exercise or when using the instructor solution.
- Create a local `reports/` directory.
- The app is a synthetic training fixture, never a production template. Manage it with `scripts/restart-practice-server.sh {start|stop|restart|status|logs}`. It runs as a user-scoped background daemon, stores its PID/log under the runtime directory, and refuses to stop an unverified process.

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
bash "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/scripts/restart-practice-server.sh" restart
# or: bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh start
```

The helper starts the server in the background and returns your shell prompt. Check readiness and lifecycle from any terminal:

```bash
curl -i http://127.0.0.1:8088/health
```

Wait for HTTP 200 before launching ZAP. Use `stop` to stop the daemon, `restart` to safely replace it, and `logs` to follow its log (`Ctrl+C` exits the log viewer only).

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

- **Target file:** `labs/L03-03-dast-zap/practice/server.py` (edit).
- **Goal:** fix the reflected XSS in `/profile`, add response security headers, verify both changes with curl, then repeat the passive and active ZAP scans.

> **Guided exercise:** Do not replace the whole file. Make the small edits below in your copied practice server. Keep `app/vulnerable_server.py` unchanged as the vulnerable reference fixture.

#### Step 2.1 — Open the file and add the required import

From the repository root:

```bash
nano labs/L03-03-dast-zap/practice/server.py
```

At the top, locate the imports:

```python
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
```

Add `import html`:

```python
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
import html
```

Do not remove or duplicate the existing imports. The `html` module is part of Python's standard library; no pip installation is required.

#### Step 2.2 — Locate the vulnerable code

Inside `Handler.do_GET()`, find the `/profile` route. The vulnerable section in the starter file looks like this:

```python
if parsed.path == "/profile":
    name = parse_qs(parsed.query).get("name", ["guest"])[0]
    # Deliberate reflected XSS: no contextual output encoding.
    body = f"<html><body><h1>Welcome {name}</h1></body></html>".encode()
    self.send_response(200)
    self.send_header("Content-Type", "text/html; charset=utf-8")
    # Deliberately missing baseline security headers.
    self.end_headers()
    self.wfile.write(body)
    return
```

The dangerous expression is `{name}`. The value comes from the HTTP request and is inserted directly into HTML. Python f-strings do not automatically escape HTML. A browser can interpret an unescaped value such as `<script>alert(1)</script>` as markup instead of ordinary text.

#### Step 2.3 — Escape the untrusted input

Keep the existing line that reads the query parameter:

```python
name = parse_qs(parsed.query).get("name", ["guest"])[0]
```

Immediately after it, add:

```python
safe_name = html.escape(name, quote=True)
```

This converts HTML-significant characters into safe character references. For example:

```python
import html

name = '<script>alert(1)</script>'
safe_name = html.escape(name, quote=True)
print(safe_name)
```

Expected output:

```text
&lt;script&gt;alert(1)&lt;/script&gt;
```

The browser can display this as text rather than interpreting it as a script element. `quote=True` also encodes quotation marks, which is useful when encoding values for HTML attributes.

#### Step 2.4 — Use the escaped value in the HTML

Replace the original line:

```python
body = f"<html><body><h1>Welcome {name}</h1></body></html>".encode()
```

with:

```python
body = f"<html><body><h1>Welcome {safe_name}</h1></body></html>".encode("utf-8")
```

**Critical:** do not calculate `safe_name` and then continue using `{name}`. The HTML template must use `{safe_name}`.

#### Step 2.5 — Add the HTTP security headers

In the same `/profile` block, find:

```python
self.send_response(200)
self.send_header("Content-Type", "text/html; charset=utf-8")
self.end_headers()
```

Change it to:

```python
self.send_response(200)
self.send_header("Content-Type", "text/html; charset=utf-8")
self.send_header("X-Content-Type-Options", "nosniff")
self.send_header("X-Frame-Options", "DENY")
self.end_headers()
```

Add both headers **before** `self.end_headers()`. That method finalizes and sends the response headers; adding headers after it is too late.

- `X-Content-Type-Options: nosniff`: tells the browser not to guess a different content type.
- `X-Frame-Options: DENY`: prevents the page from being embedded in a frame, mitigating a class of clickjacking attacks.

These are defense-in-depth controls. They do not themselves fix XSS; output encoding is the primary correction in this exercise. Do not improvise a Content Security Policy as a substitute for these two required headers.

#### Step 2.6 — Preserve the local-only server binding

At the bottom of the file, keep this exact line:

```python
server = HTTPServer(("127.0.0.1", 8088), Handler)
```

Do not change the address to `0.0.0.0` or change port 8088. The training target must remain bound to loopback.

Save in nano with `Ctrl+O`, press `Enter`, then exit with `Ctrl+X`.

Check that the expected changes are present:

```bash
grep -nE 'import html|safe_name|X-Content-Type-Options|X-Frame-Options|HTTPServer' \
  labs/L03-03-dast-zap/practice/server.py
```

#### Step 2.7 — Restart safely: detect and stop the previous lab server

Do not launch another Python server blindly. If the previous run is still listening, Python raises `OSError: [Errno 98] Address already in use`. The lab now provides a restart helper that checks port 8088 before starting.

From the repository root, run:

```bash
bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh
```

The helper supports `start`, `stop`, `restart`, `status`, and `logs`. With no argument it defaults to `restart` for compatibility. PID and log files are stored in `$XDG_RUNTIME_DIR/data2ai-l03-03-$UID` when `XDG_RUNTIME_DIR` is set, otherwise in `/tmp/data2ai-l03-03-$UID` (directory mode 700).

The helper performs these operations:

1. Checks which process is listening on TCP port 8088.
2. Reads the listener PID and its command line.
3. Stops the process only when its command line matches this lab's `practice/server.py`.
4. Waits for a graceful shutdown, then uses `SIGKILL` only if the same lab process does not stop.
5. Confirms that port 8088 is free.
6. Starts the current `practice/server.py` as a background daemon and records its PID and log path.

<badge color="success">Safe retry</badge>

**Safety safeguard:** if another application owns port 8088, the helper refuses to terminate it and exits with an error. Never kill an unknown process just because it uses the expected port.

The server is detached from the terminal. Check its status and health from any terminal:

```bash
curl -i http://127.0.0.1:8088/health
```

Expected result: HTTP 200 and `{"status":"ok"}`.

Stop it with `bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh stop`. Follow logs with `bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh logs`; press `Ctrl+C` to exit the log viewer without stopping the daemon. `start` is idempotent and will not create a second copy.

#### Step 2.8 — Verify the reflected input is escaped

Run:

```bash
curl -sG --data-urlencode 'name=<script>alert(1)</script>' \
  http://127.0.0.1:8088/profile
```

Expected response body includes:

```html
<h1>Welcome &lt;script&gt;alert(1)&lt;/script&gt;</h1>
```

The returned HTML must not contain a live `<script>alert(1)</script>` element.

Automated PASS/FAIL check:

```bash
response=$(curl -sG --data-urlencode 'name=<script>alert(1)</script>' \
  http://127.0.0.1:8088/profile)

if printf '%s' "$response" | grep -Fq '&lt;script&gt;alert(1)&lt;/script&gt;'; then
  echo "[PASS] Reflected input is HTML-escaped"
else
  echo "[FAIL] Expected escaped output was not found"
fi
```

#### Step 2.9 — Verify both response headers

Run:

```bash
curl -sSI "http://127.0.0.1:8088/profile?name=alice"
```

The response must include:

```http
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
```

Check them automatically:

```bash
headers=$(curl -sSI "http://127.0.0.1:8088/profile?name=alice")

printf '%s\n' "$headers" | grep -qi 'X-Content-Type-Options: nosniff' \
  && echo "[PASS] MIME sniffing protection" \
  || echo "[FAIL] Missing X-Content-Type-Options"

printf '%s\n' "$headers" | grep -qi 'X-Frame-Options: DENY' \
  && echo "[PASS] Clickjacking protection header" \
  || echo "[FAIL] Missing X-Frame-Options"
```

If a check fails, return to Step 2.5. Confirm the headers are in the `/profile` response block and above `self.end_headers()`.

#### Step 2.10 — Rerun the passive baseline

Keep the fixed server running. From the repository root, run:

```bash
docker run --rm --network host \
  -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-baseline.py \
  -t "http://127.0.0.1:8088/profile?name=test" \
  -J zap-after.json -I
```

This creates `practice/zap-after.json`.

#### Step 2.11 — Rerun the active scan

Run the active scan only against this disposable, authorized localhost fixture:

```bash
docker run --rm --network host \
  -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-full-scan.py \
  -t "http://127.0.0.1:8088/profile?name=test" \
  -J zap-active-after.json \
  -r zap-active-after.html
```

This creates `practice/zap-active-after.json` and `practice/zap-active-after.html`. Never run this active scan against a production, client, public or third-party target without explicit authorization.

#### Step 2.12 — Compare before and after evidence

```bash
ls -lh labs/L03-03-dast-zap/practice/*before* \
       labs/L03-03-dast-zap/practice/*after*
```

| Scan type | Before remediation | After remediation |
|---|---|---|
| Passive baseline | `zap-before.json` | `zap-after.json` |
| Active scan | `zap-active-before.json` | `zap-active-after.json` |

Expected observations:

- Missing-header alerts should disappear for the scanned response if the corresponding headers are present.
- The reflected-XSS alert (often ZAP plugin ID `40012`) should no longer be reported if the active scan successfully reaches and tests the vulnerable parameter.
- Investigate all remaining alerts; do not suppress them merely to obtain a clean report.

**Interpretation limits:** the passive baseline does not prove that reflected XSS is fixed. The active scan has finite coverage and may miss vulnerabilities. A disappearing alert is evidence about the tested path, not proof that every route and output context is safe. A clean ZAP report is not proof of security.

#### Common mistakes and troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| `Address already in use` | An earlier server still owns port 8088 | Run `ss -ltnp`, stop the exact PID, then start one server |
| Raw `<script>` still appears | The template still uses `{name}` | Change it to `{safe_name}` |
| `safe_name` is undefined | Escaping line is missing or placed too late | Define it immediately after reading `name` |
| Security header missing | Header is on the wrong route or after `end_headers()` | Add it inside `/profile`, before `end_headers()` |
| ZAP cannot connect | Server is stopped or Docker networking is wrong | Verify curl from the VM and use the documented network mode |
| No XSS alert before or after | Parameter discovery or scanner rule coverage differs | Check the manual curl result and inspect ZAP alerts and scan coverage |

> **Safety boundary:** active scanning is restricted to `http://127.0.0.1:8088/profile` in this disposable training environment. Do not scan external, client or production systems without explicit authorization.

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

Before starting the vulnerable reference server, stop the daemon with `bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh stop`. The two servers use the same port and must never run simultaneously.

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
bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh restart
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

## 14. SOLUTION — Hardened Reference Implementation

The vulnerable baseline remains unchanged in `app/vulnerable_server.py`. The complete corrected reference is provided separately in `app/hardened_server.py`.

**Learner workflow:** complete Task 2 yourself before using this reference. **Instructor / solution workflow:** copy the hardened implementation into the working practice path, then restart and validate it:

```bash
cp labs/L03-03-dast-zap/app/hardened_server.py \
   labs/L03-03-dast-zap/practice/server.py

bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh restart

curl -i http://127.0.0.1:8088/health
curl -sG --data-urlencode 'name=<script>alert(1)</script>' \
  http://127.0.0.1:8088/profile

python3 labs/L03-03-dast-zap/validation/verify.py --target practice
```

Expected profile output contains `&lt;script&gt;alert(1)&lt;/script&gt;`, not a live script element. The response also includes `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, a restrictive Content Security Policy, `Referrer-Policy: no-referrer`, and `Cache-Control: no-store`. The server remains bound to `127.0.0.1:8088`.

This file is a teaching reference, not a production-ready application. Do not replace the vulnerable baseline before capturing the required before-remediation scans.

## 15. CLEANUP
Stop the API with `bash labs/L03-03-dast-zap/scripts/restart-practice-server.sh stop`, remove the ZAP container and temporary reports after sanitizing evidence, and confirm port 8088 is no longer listening.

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
