# L02-01 — Scan and Triage a Container Image

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Practitioner** · **120 minutes**

## 1. Business Scenario

SecureBank must review its transaction API image before promotion. A scanner report alone is not a release decision — the team needs machine-readable evidence and a reasoned triage that separates scanner signals from risk decisions.

> **Release project — Phase 2/5 — Build & harden.** The first candidate image exists; before promotion, inventory what's actually inside it. **In:** any container image. **Out:** Trivy JSON scan reports + `triage-summary.md` — and the Trivy install every later lab reuses. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Use Trivy against a local image and synthetic repository fixtures, produce machine-readable evidence, and document severity, fix availability, applicability and runtime exposure.

> **You will produce:** `practice/image-vulnerabilities.json`, `practice/filesystem.json`, `practice/secret-fixture.json` (scan evidence), `practice/triage-summary.md` (your analysis), `practice/validation-evidence.txt` (grader output).

> **Depends on:** L00-01 (Docker). Feeds: the image you scan here is re-hardened in L02-02 and SBOM'd in L04-01.

## 3. Learning Objectives

- Run image, filesystem and secret scans.
- Record Trivy version, DB metadata, scan time and image digest.
- Export and inspect JSON reports.
- Assess severity, fix availability, applicability and runtime exposure.
- Configure a gate without hiding findings.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart TD
  Source[Source and fixtures] --> FS[Filesystem scan]
  Source --> Secret[Secret scan]
  Dockerfile[Dockerfile] --> Build[Local build]
  Build --> Image[Local image]
  Image --> Scan[Image scan]
  FS --> Evidence[JSON evidence]
  Secret --> Evidence
  Scan --> Evidence
  Evidence --> Triage[Human triage and gate]
```

The scanner is a reporting tool, not an enforcement point: triage and the gate are the trust boundary where findings become decisions.

## 5. Prerequisites

- Docker Engine (see L00-01 Task 0 if absent), Git, Python 3.
- **Trivy v0.76.0** (pinned for this course). Install on Linux/macOS from the official channel:

  ```bash
  curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh \
    | sudo sh -s -- -b /usr/local/bin v0.76.0
  trivy --version   # expect "Version: 0.76.0"
  ```

- Initial DB download requires approved registry access or a preloaded approved cache. Record exact versions; never infer a certified version from an unpinned package-manager install.

<details>
<summary>Hint — Windows/WSL2</summary>

Inside WSL2, the same install.sh works if you have `sudo`. Prefer installing Trivy inside WSL2 rather than using the Windows binary, so paths and the local Docker socket behave identically to the Linux lab.

</details>

## 6. Starter Environment

- `labs/L02-01-container-scanning/fixtures/secret-fixture.conf` — synthetic fake credential for the secret scan (never a real secret).
- `labs/L02-01-container-scanning/fixtures/trivy-secret.yaml` — scanner config for the fixture.
- `labs/L02-02-container-hardening/starter/Dockerfile` — the image under test (built locally in Task 1).
- `practice/` — your working directory.
- `validation/verify.py` — local self-grader.
- `scripts/` — paste-proof helpers: `scan-image.sh`, `scan-filesystem.sh`, `scan-secret-fixture.sh`, `write-triage-summary.sh`.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant Img as Image
    participant T as Trivy
    participant R as Report
    Dev->>Img: docker pull / build
    Img->>T: trivy image <name>
    T->>T: match CVE db (OS + app pkgs)
    T-->>R: findings by severity
    R-->>Dev: HIGH/CRIT list → triage input
```

Trivy can inspect image packages, filesystem dependencies, secrets and configuration. These scanners have different coverage. A successful scan proves only that the scan completed. Vulnerability results depend on the DB snapshot; do not promise a fixed CVE count.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize `practice/` and scan the training image and filesystem

- **Working directory:** repository root
- **Target files:** `labs/L02-01-container-scanning/practice/image-vulnerabilities.json`, `practice/filesystem.json` (create)

1. Create your practice branch and directories:

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
   git checkout main && git pull   # sync the latest course content
   git switch -c practice/L02-01 2>/dev/null || git switch practice/L02-01   # create or reuse your branch
   git merge main --no-edit   # carry the latest fixes onto it
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice"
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


2. Build the starter image and run Trivy image + filesystem scans into `practice/`:

   ```bash
   bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-image.sh"
   bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-filesystem.sh"
   ```

   <details>
   <summary>The raw commands the scripts run</summary>

   ```bash
   trivy --version
   trivy image --download-db-only
   docker build -t securebank-api:training -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter"
   trivy image --scanners vuln --format json --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/image-vulnerabilities.json" securebank-api:training
   trivy fs --scanners vuln,secret,misconfig --format json --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/filesystem.json" .
   ```

   </details>

3. Also scan the synthetic secret fixture:

   ```bash
   bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-secret-fixture.sh"
   ```

   <details>
   <summary>The raw command the script runs</summary>

   ```bash
   trivy fs --secret-config "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/trivy-secret.yaml" \
     --scanners secret --format json \
     --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/secret-fixture.json" \
     "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/secret-fixture.conf"
   ```

   </details>

### Reading your results — before you write triage

A scan number is a *signal*, not a verdict. Read yours against this frame:

| What you see | What it actually means | What to do with it |
|---|---|---|
| `251 vulnerabilities` | Matches between installed packages and **today's CVE DB snapshot** — not 251 incidents | Never quote the raw count alone; always attach the DB timestamp |
| `HIGH 54, MEDIUM 87, LOW 90` | Severity = upstream CVSS score of the *package CVE*, not your exposure | Rank by severity × fixability, not severity alone |
| `UNKNOWN 20` | CVEs recorded but **not yet severity-scored** | Re-check after the next DB refresh; do not silently drop them |
| Top pkgs: `libc`, `openssl`, `sqlite` | ~70% of findings live in the **base image** (`python:3.12-slim`/debian), not in your code | The main remediation is *changing the base image*, not patching `app.py` |
| `Fixable: 64/251` | Only ~25% have a `FixedVersion` (a real upgrade path) | Gate on *fixable* HIGH/CRITICAL; document accepted risk for the rest |

**Two traps to name in your summary:**

- *Scanner exit 0 ≠ clean.* A scan proves the scan ran — an empty result can mean coverage gaps or a failed target, not safety.
- *"Zero vulnerabilities" is not a realistic gate* on a Debian-based image. A defensible gate sounds like: **block promotion on findings that have a fix; record accepted risk for the rest.**

### Task 2 — Document triage in `practice/triage-summary.md`

- **Target file:** `labs/L02-01-container-scanning/practice/triage-summary.md` (create)
- **Goal:** Record image digest, Trivy version/DB metadata, top findings by severity/package, fix availability, and confirm no raw secret value is copied.

Generate a pre-filled summary from your real scan numbers, then review and edit the **Decision** line — it is your analysis:

```bash
bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/write-triage-summary.sh"
code "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/triage-summary.md"   # review + edit (or: nano …)
```

<details>
<summary>Hint — Inspect JSON findings quickly with Python</summary>

Use `python3 -c "import json, pathlib; d=json.loads(pathlib.Path('labs/L02-01-container-scanning/practice/image-vulnerabilities.json').read_text()); print(sorted(d))"` to inspect report keys before writing your summary.

</details>

#### From report to remediation — use the findings to harden the image

The JSON report is not the end product — it drives the Dockerfile changes in L02-02. Extract the actionable column (`FixedVersion`) into a remediation table:

```bash
python3 - <<'EOF'
import json
d = json.load(open("practice/image-vulnerabilities.json"))
for r in d.get("Results", []):
    for v in r.get("Vulnerabilities") or []:
        print(f"{v['Severity']:8} {v['PkgName']:15} {v['InstalledVersion']:12} -> {v.get('FixedVersion','NO FIX')}  {v['VulnerabilityID']}")
EOF
```

Then map each row to a fix layer in `labs/L02-02-container-hardening/practice/Dockerfile`:

| Package kind | Report field | Remediation |
|---|---|---|
| OS package (e.g. `zlib1g`) | `FixedVersion` = `1:1.3` | Newer base image tag/digest, or `apt-get install -y --only-upgrade <pkg>` layer |
| Python package (e.g. `urllib3`, `setuptools`) | `FixedVersion` = `3.0.14` / `2.3.2` | Bump the pin in `requirements.txt`, or `pip install -U <pkg>==<FixedVersion>` before the app copy |
| `NO FIX` | — | Compensating control: drop the package if unused, document exposure in `triage-summary.md` (that is a *risk decision*, not a scan output) |

Close the loop — rebuild with the hardened Dockerfile, re-run the same scan against the new tag, and confirm the `FixedVersion` rows disappeared:

```bash
docker build -t securebank-api:hardened "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
trivy image --scanners vuln --format json \
  --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/image-vulnerabilities-hardened.json" \
  securebank-api:hardened
```

Update `triage-summary.md` with the before/after counts — that delta *is* the evidence the control worked.

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why must you record the Trivy DB metadata/timestamp rather than only the scan result?
2. A scan exits 0 with zero findings — what could that mean besides "no vulnerabilities"?

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — image-vulnerabilities.json is valid Trivy JSON
[PASS] Task 1 — filesystem.json is valid Trivy JSON
[PASS] Task 2 — triage-summary.md documents findings without raw secret values
LAB SCORE: 3/3 PASS
```

## 10. BREAK — Controlled Failure

**Step 1 — Scan the synthetic fake-token fixture** (it is not a valid credential, but the scanner must still report it):

```bash
bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-secret-fixture.sh" --table
```

<details>
<summary>The raw command the script runs</summary>

```bash
trivy fs --secret-config "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/trivy-secret.yaml" \
  --scanners secret --format table "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/secret-fixture.conf"
```

</details>

Expected: a `secret` finding naming the fixture file. Capture the finding without copying its value into evidence. A second controlled break: point `--format json` at a nonexistent path and note the difference between *scanner error* and *clean scan*.

## 11. FIX — Diagnosis and Remediation

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

**Step 1 — Produce a clean copy of the fixture** (remove the synthetic secret without touching the original):

```bash
cp "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/secret-fixture.conf" /tmp/clean.conf
sed -i 's/=.*/=<removed>/' /tmp/clean.conf
```

**Step 2 — Rescan the clean copy — the finding must disappear:**

```bash
bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-secret-fixture.sh" /tmp/clean.conf --table
```

Expected: no secret findings.

If a real credential is ever found, revoke/rotate it first; deleting a line alone is insufficient. Preserve unrelated findings and avoid broad exclusions.

## 12. EXPLAIN — Engineering Reasoning

Explain why scanner exit code is not a complete risk assessment, why CVE output changes over time, how reachability and exposure affect triage, and why reports must be published even when a gate fails.

## 13. CHALLENGE — Independent Engineering

Scan a second instructor-selected local image. Submit a triage table with artifact digest, DB metadata, severity, package, fix, applicability, business impact and remediation. If no findings are returned, explain the coverage and evidence; do not invent a minimum count.

## 14. SOLUTION — Reference Implementation

Instructor reference material is separate. Complete the challenge first.

## 15. CLEANUP

```bash
docker image rm securebank-api:training
rm -rf reports /tmp/clean.conf
```

## 16. Evidence Checklist

- [ ] Image and filesystem scans complete.
- [ ] JSON reports parse.
- [ ] Tool version, DB metadata, scan timestamp and image digest recorded.
- [ ] Findings grouped by severity and package.
- [ ] Applicability and fix availability reviewed.
- [ ] Scanner failure is not reported as a clean scan.

## 17. Troubleshooting

| Symptom | Evidence | Likely cause | Response |
|---|---|---|---|
| DB download fails | Registry/network error | Egress/proxy | Approved preloaded cache; record provenance |
| Empty findings | Empty result arrays | Clean target or coverage gap | Inspect package inventory and scanner logs |
| Scan slow | DB download/layer analysis | Cold cache or large image | Prewarm approved DB and reduce image size |
| Non-zero exit | Scanner output | Policy or execution failure | Inspect report; distinguish gate from scanner error |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L02-01/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

Reproducible scan evidence, reasoned triage, successful synthetic-secret Break/Fix and verified cleanup.
