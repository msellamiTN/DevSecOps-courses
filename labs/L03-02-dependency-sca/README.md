# L03-02 — Dependency Inventory and Software Composition Analysis

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank must understand which third-party packages are shipped, which advisories apply, and whether a safe update is available before releasing the transaction API.

> **Release project — Phase 3/5 — Application security testing.** Dependencies are the second attack surface: audit the intentionally-vulnerable `urllib3 1.25.8` pin (21 advisories), bump to a patched release, document the triage. **In:** vulnerable requirements fixture. **Out:** patched `requirements.txt` + `triage-record.md`. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Produce a reproducible dependency assessment, triage advisories in context, remediate a vulnerable dependency and preserve evidence of the retest.

> **You will produce:** `practice/requirements.txt` (exact, patched pins), `practice/triage-record.md` (advisory analysis), `practice/validation-evidence.txt` (grader output).

> **Depends on:** L02-01 (Trivy). Feeds: the SBOM/risk policy you touch here is exercised end-to-end in L04-01.

## 3. Learning Objectives
- Distinguish direct/transitive dependencies and installed/shipped components.
- Run pip-audit against intentionally vulnerable and patched fixtures.
- Assess affected versions, reachability, exploitability and fixed versions.
- Generate an SBOM and explain inventory limitations.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Manifest[Dependency manifest] --> Resolver[Isolated resolver / venv]
  Resolver --> Inventory[Resolved dependency inventory]
  Inventory --> Audit[pip-audit + advisory source]
  Inventory --> SBOM[CycloneDX / SPDX generator]
  Audit --> Triage[Engineering triage]
  SBOM --> Triage
  Triage --> Gate[Release policy]
  Gate -->|block| Update[Update / exception review]
  Update --> Resolver
```
Dependency manifests and packages are external inputs. Advisory services are external intelligence sources whose data can change over time.

## 5. Prerequisites
Python 3.12+ with `python3-venv`, Git, pip, pip-audit 2.10.1 (CI reference), Trivy 0.76.0 for image-level SBOM generation (see L02-01 for the pinned install), and network access to package/advisory sources. Use an isolated environment.

## 6. Starter Environment
- `fixtures/requirements.insecure.txt`: vulnerable urllib3 1.25.8 fixture.
- `fixtures/requirements.baseline.txt`: patched urllib3 2.8.0 fixture.
- The Academy CI generates CycloneDX and SPDX inventories from the hardened SecureBank image; this is distinct from a Python environment inventory.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant M as Manifest/lockfile
    participant S as SCA scanner
    participant DB as Vuln DB (OSV/GHSA)
    Dev->>S: scan dependencies
    S->>M: resolve direct + transitive
    M-->>S: package@version list
    S->>DB: match CVE/GHSA
    DB-->>S: affected ranges
    S-->>Dev: vuln deps → pin/upgrade → rescan
```
SCA identifies known advisories associated with packages. Presence does not alone prove reachability or exploitability; absence does not prove safety. Record advisory source and update time because vulnerability intelligence is dynamic.

> **Deck variant (lab 03.2):** the instructor deck performs this audit with `trivy fs` instead of pip-audit — e.g. `trivy fs --scanners vuln --format json -o evidence/sca.json .` scans manifests *and* can emit a CycloneDX SBOM in the same tool. pip-audit is the Python-native reference used here; `trivy fs` generalizes to polyglot trees. Either satisfies the SCA control — record which tool produced your evidence.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize `practice/requirements.txt` and audit the vulnerable baseline

- **Working directory:** repository root
- **Target file:** `labs/L03-02-dependency-sca/practice/requirements.txt` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L03-02 2>/dev/null || git switch practice/L03-02   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice"
cp "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/fixtures/requirements.insecure.txt" "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/requirements.txt"

python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install "pip-audit==2.10.1"
pip-audit -r "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/requirements.txt" --format=json --output "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/sca-before.json" || true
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


On PowerShell activate with `.venv\Scripts\Activate.ps1`. Never install vulnerable packages globally.

### Task 2 — Remediate `practice/requirements.txt` and record triage

- **Target files:** `labs/L03-02-dependency-sca/practice/requirements.txt` (edit), `practice/triage-record.md` (create)

1. Update `practice/requirements.txt` to a patched pinned version (for example `urllib3==2.8.0`).
2. Rerun `pip-audit -r `labs/L03-02-dependency-sca/practice/requirements.txt` --format=json --output `labs/L03-02-dependency-sca/practice/sca-after.json` (must exit 0).
3. Write `practice/triage-record.md` documenting package, advisory ID, reachability, fixed version, and report hashes.

   <details>
   <summary>⚡ **Shortcut** — scaffold the record without an editor</summary>

   ```bash
   cat > "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/triage-record.md" <<'EOF'
   # Triage Record — L03-02 dependency SCA

   - **Package:** urllib3
   - **Advisory:** <GHSA/CVE id from sca-before.json>
   - **Reachability:** <is the vulnerable code path actually called?>
   - **Fixed version:** urllib3==2.8.0
   - **Report hashes:** sca-before.json sha256=<…> · sca-after.json sha256=<…>
   - **Decision:** <why the bump is safe / accepted risk if not bumped>
   EOF
   ```

   </details>

<details>
<summary>Hint — Common finding gate</summary>

You can also test your `sca-before.json` and `sca-after.json` through `python3 scripts/module-03/finding_gate.py`.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why is an exact `==` pin required for a reproducible SCA gate, and what does `>=` permit instead?
2. A CVE is fixed in a newer release — what else must you confirm before bumping the pin?

Run the local grader against `practice/`:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — practice/requirements.txt uses exact == pins and replaces insecure pin
[PASS] Task 2 — practice/triage-record.md documents SCA triage
LAB SCORE: 2/2 PASS
```

## 10. BREAK — Controlled Failure

**Step 1 — Re-pin the vulnerable version in a throwaway copy** (never regress `practice/requirements.txt` — work on `/tmp` files):

```bash
cp "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/requirements.txt" /tmp/req-broken.txt
sed -i 's/^urllib3==.*/urllib3==1.25.8/' /tmp/req-broken.txt
python3 -m pip install -q -r /tmp/req-broken.txt --target /tmp/sca-broken-lib 2>/dev/null
```

**Step 2 — Re-audit the downgraded pin:**

```bash
python3 -m pip_audit -r /tmp/req-broken.txt 2>&1 | tail -6; echo "exit=$?"
```

Expected: ~20 advisories reappear for `urllib3 1.25.8` and the audit exits non-zero.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Identify the affected range and supported fixed release, then restore the patched pin:**

```bash
sed -i 's/^urllib3==.*/urllib3==2.8.0/' /tmp/req-broken.txt
```

**Step 2 — Re-audit and confirm clean:**

```bash
python3 -m pip_audit -r /tmp/req-broken.txt   # expect: no known vulnerabilities
```

**Step 3 — Confirm `practice/` still passes:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/validation/verify.py" --target practice
```

Explain compatibility and deployment impact; do not suppress a finding solely because reachability is uncertain.

## 12. EXPLAIN — Engineering Reasoning
Explain why dependency presence, reachability, exploitability and business risk are different questions. Explain why advisory feeds and expected CVE counts are not deterministic test oracles.

## 13. CHALLENGE — Independent Engineering
Choose a transitive dependency finding. Submit the dependency path, advisory evidence, affected range, reachability analysis, patch/exception decision, regenerated inventory and retest record.

## 14. SOLUTION — Reference Implementation
The patched baseline fixture and Academy CI assertions provide the reference behavior. A clean result means the selected fixture is patched; it is not a general statement that the application is vulnerability-free.

## 15. CLEANUP
Deactivate and remove the virtual environment, delete temporary reports after hashing sanitized evidence, and remove temporary image tags. Do not commit raw environment dumps.

## 16. Evidence Checklist
- [ ] Exact commit, OS/build and tool versions recorded.
- [ ] Vulnerable and patched manifests audited.
- [ ] Advisory source and timestamp recorded.
- [ ] Direct/transitive and reachability assessment documented.
- [ ] SBOM format, generator, image digest and hashes recorded where applicable.
- [ ] Remediation retested and cleanup verified.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| pip-audit cannot resolve | Resolver/network log | Package index or proxy unavailable | Verify configured index/proxy; record BLOCKED if unavailable |
| Unexpected advisory count | Advisory timestamp and JSON | Feed update or dependency drift | Review the advisory; avoid fixed-count assertions |
| Patched fixture still flags | Package/version path | Transitive vulnerable package remains | Inspect resolved tree and update the actual dependency |
| SBOM inventory empty | Generator output and image ID | Wrong image/tag or unsupported scan target | Verify image exists and scan exact digest |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Execute resolver-backed scans on both snapshots, record OS/build, Python/pip/pip-audit versions, advisory source/time, positive/negative outcomes, SBOM generation where supported, cleanup and hashed evidence. Network/advisory outages are BLOCKED, not PASS. GitHub Actions results remain separate.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 2/2 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L03-02/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done
The learner provides reproducible positive/negative SCA results, a defensible triage decision, patched dependency evidence, an SBOM where required and verified cleanup.
