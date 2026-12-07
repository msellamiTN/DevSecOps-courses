#!/usr/bin/env python3
"""Local self-practice grader for L05-02 (SecureBank Delivery Capstone)."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_DIR.parent.parent
CAPSTONE_GATE = REPO_ROOT / "scripts" / "module-05" / "capstone_evidence_gate.py"


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    manifest = target_dir / "capstone-manifest.json"
    evidence_root = target_dir / "evidence"

    if manifest.is_file() and evidence_root.is_dir():
        proc = subprocess.run(
            [sys.executable, str(CAPSTONE_GATE), "--manifest", str(manifest), "--evidence-root", str(evidence_root)],
            capture_output=True,
            text=True,
        )
        checks.append(("Task 1 — capstone_evidence_gate.py passes on practice/capstone-manifest.json", proc.returncode == 0, (proc.stderr or proc.stdout).strip()[:240]))
    else:
        checks.append(("Task 1 — practice/capstone-manifest.json and practice/evidence/ exist", False, f"Copy starter/capstone-manifest.template.json to {manifest} and create {evidence_root}"))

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
    parser = argparse.ArgumentParser(description="Verify L05-02 capstone practice.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
