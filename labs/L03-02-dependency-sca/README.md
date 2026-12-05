# L03-02 — Dependency Inventory and SCA

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Create a reproducible dependency inventory, understand vulnerability metadata and decide whether a finding is relevant to the deployed application.

## Build

1. Inspect `fixtures/requirements.insecure.txt` and `fixtures/requirements.baseline.txt`.
2. Generate a lock/installation report in an isolated virtual environment; do not install vulnerable dependencies into a workstation-wide Python environment.
3. Run pip-audit and record its exact version, advisory source/update time, package version, advisory ID, fixed version and direct/transitive status.
4. Export an SBOM (CycloneDX or SPDX) and preserve the generator version and file hash.

## Automated CI exercise

The Academy workflow pins **pip-audit 2.10.1** and runs two resolver-backed scans:

- **Positive fixture:** `urllib3==1.25.8` must produce at least one advisory; pip-audit's expected vulnerability exit status is 1.
- **Negative fixture:** `urllib3==2.8.0` must produce valid JSON with zero advisories.

The workflow validates the JSON schema and positive/negative behavior, then archives machine-readable reports with the Academy security evidence. Advisory results are time-dependent: the acceptance test asserts that the deliberately old dependency is reported and the patched baseline is clean, not a fixed CVE count. If advisory intelligence changes, review and deliberately refresh the fixture rather than weakening the test.

Run the scan locally in a disposable virtual environment:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install "pip-audit==2.10.1"
pip-audit -r labs/L03-02-dependency-sca/fixtures/requirements.insecure.txt --format=json --output sca-report.json
```

On Windows PowerShell activate with `.venv\\Scripts\\Activate.ps1`. Tool installation and advisory results are network- and database-dependent; record versions and timestamps. Do not assert a fixed vulnerability count.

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
