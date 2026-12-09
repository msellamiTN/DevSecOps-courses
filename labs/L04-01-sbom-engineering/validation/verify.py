#!/usr/bin/env python3
"""Local self-practice grader for L04-01 (SBOM Engineering & Risk Gate)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_DIR.parent.parent
SBOM_VALIDATE = REPO_ROOT / "scripts" / "module-04" / "sbom_validate.py"
RISK_GATE = REPO_ROOT / "scripts" / "module-04" / "sbom_risk_gate.py"
RISK_POLICY = REPO_ROOT / "policy" / "sbom-risk-policy.example.json"


def run_json_gate(target_dir: Path) -> tuple[bool, str]:
    scanner_report = target_dir / "trivy-vulns.json"
    cdx = target_dir / "securebank.cdx.json"
    decision_file = target_dir / "sbom-risk-decision.json"
    if not all(path.is_file() for path in (scanner_report, cdx, decision_file, RISK_POLICY)):
        return False, "Require trivy-vulns.json, CycloneDX SBOM, decision JSON and repository policy"

    try:
        learner_decision = json.loads(decision_file.read_text(encoding="utf-8"))
        if not isinstance(learner_decision, dict):
            return False, "Decision root must be a JSON object"
        if learner_decision.get("decision") not in {"PASS", "REJECT"}:
            return False, "Decision must be exactly PASS or REJECT"
        if not isinstance(learner_decision.get("findings"), list):
            return False, "Decision must contain a findings array"
        if not isinstance(learner_decision.get("component_count"), int) or learner_decision["component_count"] < 1:
            return False, "Decision must contain a positive component_count"

        with tempfile.TemporaryDirectory(prefix="l04-01-gate-") as tmp:
            recomputed_path = Path(tmp) / "recomputed-decision.json"
            proc = subprocess.run(
                [
                    sys.executable, str(RISK_GATE),
                    "--cyclonedx", str(cdx),
                    "--vulnerabilities", str(scanner_report),
                    "--policy", str(RISK_POLICY),
                    "--output", str(recomputed_path),
                ],
                capture_output=True,
                text=True,
            )
            if proc.returncode not in (0, 1):
                return False, f"Risk gate execution error (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[:240]}"
            recomputed = json.loads(recomputed_path.read_text(encoding="utf-8"))
            for field in ("decision", "component_count", "findings", "unknown_license_components"):
                if learner_decision.get(field) != recomputed.get(field):
                    return False, f"Stored decision does not match recomputed gate field: {field}"
            expected_rc = 1 if recomputed["decision"] == "REJECT" else 0
            if proc.returncode != expected_rc:
                return False, "Risk gate exit code is inconsistent with its decision"
        return True, "Stored decision matches a fresh evaluation of scanner report, SBOM and policy"
    except (OSError, json.JSONDecodeError, TypeError, KeyError) as exc:
        return False, f"Cannot validate risk decision: {exc}"


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    cdx = target_dir / "securebank.cdx.json"
    spdx = target_dir / "securebank.spdx.json"
    hashes = target_dir / "sbom.sha256"
    artifact = target_dir / "securebank-image.tar"

    if all(path.is_file() for path in (cdx, spdx, hashes, artifact)):
        proc = subprocess.run(
            [
                sys.executable, str(SBOM_VALIDATE),
                "--cyclonedx", str(cdx),
                "--spdx", str(spdx),
                "--hashes", str(hashes),
                "--artifact", str(artifact),
            ],
            capture_output=True,
            text=True,
        )
        checks.append((
            "Task 1 — CycloneDX, SPDX, input archive and SHA-256 sidecar validate",
            proc.returncode == 0,
            (proc.stderr or proc.stdout).strip()[:240],
        ))
    else:
        checks.append((
            "Task 1 — SBOMs, immutable input archive and sidecar exist",
            False,
            "Create securebank-image.tar, both SBOMs and sbom.sha256 in practice/",
        ))

    ok, hint = run_json_gate(target_dir)
    checks.append((
        "Task 2 — stored risk decision matches a fresh policy evaluation",
        ok,
        hint,
    ))

    passed = 0
    for name, success, detail in checks:
        if success:
            passed += 1
            print(f"[PASS] {name}")
        else:
            passed += 0
            print(f"[FAIL] {name} — Hint: {detail}")

    print(f"LAB SCORE: {passed}/{len(checks)} PASS")
    return 0 if passed == len(checks) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify L04-01 SBOM practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
