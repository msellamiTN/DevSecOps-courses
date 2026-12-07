#!/usr/bin/env python3
"""Local self-practice grader for L03-02 (Dependency SCA)."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    insecure_text = (LAB_DIR / "fixtures" / "requirements.insecure.txt").read_text(encoding="utf-8", errors="replace").strip()

    req = target_dir / "requirements.txt"
    if req.is_file():
        lines = [ln.strip() for ln in req.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip() and not ln.strip().startswith("#")]
        all_pinned = bool(lines) and all("==" in ln for ln in lines)
        not_insecure = req.read_text(encoding="utf-8", errors="replace").strip() != insecure_text
        checks.append(("Task 1 — practice/requirements.txt uses exact == pins and replaces insecure pin", all_pinned and not_insecure, "Update vulnerable package versions with exact == pins in practice/requirements.txt"))
    else:
        checks.append(("Task 1 — practice/requirements.txt exists", False, f"Copy fixtures/requirements.insecure.txt to {req} and update pins"))

    triage = target_dir / "triage-record.md"
    if triage.is_file():
        ok = len(triage.read_text(encoding="utf-8", errors="replace").strip()) >= 40
        checks.append(("Task 2 — practice/triage-record.md documents SCA triage", ok, "Record package, CVE/advisory, reachability, and fix version in practice/triage-record.md"))
    else:
        checks.append(("Task 2 — practice/triage-record.md exists", False, f"Create {triage}"))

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
    parser = argparse.ArgumentParser(description="Verify L03-02 SCA practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
