#!/usr/bin/env python3
"""Local self-practice grader for L05-01 (Secure CI/CD Pipeline)."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_DIR.parent.parent
WORKFLOW_POLICY = REPO_ROOT / "scripts" / "module-05" / "workflow_policy.py"
POLICY_FILE = LAB_DIR / "policy" / "workflow-security-policy.json"


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    wf = target_dir / "secure-pipeline.yml"

    if wf.is_file():
        proc = subprocess.run(
            [sys.executable, str(WORKFLOW_POLICY), "--workflow", str(wf), "--policy", str(POLICY_FILE)],
            capture_output=True,
            text=True,
        )
        checks.append(("Task 1 — workflow_policy.py passes on practice/secure-pipeline.yml", proc.returncode == 0, (proc.stderr or proc.stdout).strip()[:240]))
    else:
        checks.append(("Task 1 — practice/secure-pipeline.yml exists", False, f"Copy starter/insecure-pipeline.yml to {wf} and remediate all violations"))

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
    parser = argparse.ArgumentParser(description="Verify L05-01 secure pipeline practice.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
