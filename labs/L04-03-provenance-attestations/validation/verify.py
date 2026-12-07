#!/usr/bin/env python3
"""Local self-practice grader for L04-03 (Provenance & Release Policy)."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_DIR.parent.parent
RELEASE_POLICY = REPO_ROOT / "scripts" / "module-04" / "release_policy.py"


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    ev = target_dir / "release-evidence.json"
    pol = target_dir / "release-policy.json"

    if ev.is_file() and pol.is_file():
        proc = subprocess.run(
            [sys.executable, str(RELEASE_POLICY), "--evidence", str(ev), "--policy", str(pol)],
            capture_output=True,
            text=True,
        )
        checks.append(("Task 1 — release_policy.py passes on practice/release-evidence.json & release-policy.json", proc.returncode == 0, (proc.stderr or proc.stdout).strip()[:200]))
    else:
        checks.append(("Task 1 — release-evidence.json and release-policy.json exist in practice/", False, "Create both release-evidence.json and release-policy.json in practice/"))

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
    parser = argparse.ArgumentParser(description="Verify L04-03 provenance practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
