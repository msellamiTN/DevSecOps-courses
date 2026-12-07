#!/usr/bin/env python3
"""Local self-practice grader for L04-01 (SBOM Engineering & Risk Gate)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_DIR.parent.parent
SBOM_VALIDATE = REPO_ROOT / "scripts" / "module-04" / "sbom_validate.py"


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    cdx = target_dir / "securebank.cdx.json"
    spdx = target_dir / "securebank.spdx.json"
    hashes = target_dir / "sbom.sha256"

    if cdx.is_file() and spdx.is_file() and hashes.is_file():
        proc = subprocess.run(
            [sys.executable, str(SBOM_VALIDATE), "--cyclonedx", str(cdx), "--spdx", str(spdx), "--hashes", str(hashes)],
            capture_output=True,
            text=True,
        )
        checks.append(("Task 1 — sbom_validate.py passes on CycloneDX, SPDX, and SHA-256 sidecar", proc.returncode == 0, (proc.stderr or proc.stdout).strip()[:200]))
    else:
        checks.append(("Task 1 — SBOM files and sbom.sha256 exist in practice/", False, "Generate securebank.cdx.json, securebank.spdx.json, and sbom.sha256"))

    decision = target_dir / "sbom-risk-decision.json"
    if decision.is_file():
        try:
            doc = json.loads(decision.read_text(encoding="utf-8"))
            ok = isinstance(doc, dict) and ("decision" in doc or "status" in doc)
            checks.append(("Task 2 — sbom-risk-decision.json records policy evaluation", ok, "Run scripts/module-04/sbom_risk_gate.py --output practice/sbom-risk-decision.json"))
        except json.JSONDecodeError as exc:
            checks.append(("Task 2 — sbom-risk-decision.json is valid JSON", False, str(exc)))
    else:
        checks.append(("Task 2 — practice/sbom-risk-decision.json exists", False, f"Missing {decision}"))

    passed = 0
    for name, ok, hint in checks:
        if ok:
            passed += 1
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name} — Hint: {hint}")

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
