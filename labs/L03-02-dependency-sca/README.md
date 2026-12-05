# L03-02 — Dependency Inventory and SCA

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Create a reproducible dependency inventory, understand vulnerability metadata and decide whether a finding is relevant to the deployed application.

## Build

1. Inspect `fixtures/requirements.insecure.txt` and `fixtures/requirements.baseline.txt`.
2. Generate a lock/installation report in an isolated virtual environment; do not install vulnerable dependencies into a workstation-wide Python environment.
3. Run a selected SCA tool (for example pip-audit) and record its exact version, advisory database/update time, package version, advisory ID, fixed version and direct/transitive status.
4. Export an SBOM (CycloneDX or SPDX) and preserve the generator version and file hash.

Example commands (use a disposable environment):

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pip-audit
pip-audit -r labs/L03-02-dependency-sca/fixtures/requirements.insecure.txt --format json --output sca-report.json
```

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`. Tool installation and advisory results are network- and database-dependent; record versions and timestamps. Do not assert a fixed vulnerability count.

## Triage

For each advisory, determine:
- Is the vulnerable package actually shipped?
- Is the affected code path reachable?
- Are vulnerable functions invoked with attacker-controlled input?
- Is a fixed release available and compatible?
- Is there a compensating control or a documented temporary exception?

## Break / Fix / Challenge

- Break: pin a vulnerable release in a disposable environment and inspect SCA output.
- Fix: update to a supported patched release, regenerate the lockfile and rerun the scanner.
- Challenge: explain why a package with a CVE may still require contextual risk analysis, and why reachability does not automatically make an advisory safe to ignore.

## Cleanup

Deactivate and delete the virtual environment and remove local reports after recording sanitized evidence. Never commit credentials or full environment dumps.