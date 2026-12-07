#!/usr/bin/env python3
"""Local self-practice grader for L00-03 (Signed Git + Secret-Scanning Hook)."""
from __future__ import annotations

import argparse
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent

SIGNING_MARKERS = ("commit.gpgsign=true", "gpgsign = true", "signingkey", "Good signature",
                   "Signature made", "gpg: Signature", "BEGIN SSH SIGNATURE", "BEGIN PGP SIGNATURE")
DETECTION_MARKERS = ("AKIAIOSFODNN7EXAMPLE", "D2AI-TRAINING-SECRET", "leaks found", "Finding:", "Secret:")
CLEAN_MARKERS = ("no leaks found", "leaks found: 0", "0 findings", "no leaks")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    pcc = target_dir / "pre-commit-config.yaml"
    if pcc.is_file():
        text = pcc.read_text(encoding="utf-8", errors="replace")
        ok = "gitleaks" in text and "id:" in text
        checks.append(("Task 1 — pre-commit hook installed for gitleaks", ok, "Config must reference the gitleaks hook id"))
    else:
        checks.append(("Task 1 — practice/pre-commit-config.yaml exists", False, f"Copy starter/pre-commit-config.yaml to {pcc}"))

    sig = target_dir / "signing-evidence.txt"
    if sig.is_file():
        text = sig.read_text(encoding="utf-8", errors="replace")
        ok = any(m in text for m in SIGNING_MARKERS) and len(text.strip()) > 20
        checks.append(("Task 2 — signing-evidence.txt shows commit-signing config and a verified signature", ok, "Capture `git config --list | grep sign` AND `git log --show-signature -1`"))
    else:
        checks.append(("Task 2 — practice/signing-evidence.txt exists", False, "Capture signing config + `git log --show-signature` output"))

    rep = target_dir / "gitleaks-report.txt"
    if rep.is_file():
        text = rep.read_text(encoding="utf-8", errors="replace")
        ok = any(m in text for m in DETECTION_MARKERS) and len(text.strip()) > 20
        checks.append(("Task 3 — gitleaks-report.txt shows the planted secret was detected", ok, "Run gitleaks on fixtures/planted-secret/ and capture the report — it must show the finding"))
    else:
        checks.append(("Task 3 — practice/gitleaks-report.txt exists", False, "Run gitleaks detect on the fixture and tee the output"))

    clean = target_dir / "gitleaks-clean.txt"
    if clean.is_file():
        text = clean.read_text(encoding="utf-8", errors="replace")
        ok = any(m in text.lower() for m in CLEAN_MARKERS)
        checks.append(("Task 4 — gitleaks-clean.txt shows a clean rescan after remediation", ok, "Remove the secret, rescan, capture 'no leaks found'"))
    else:
        checks.append(("Task 4 — practice/gitleaks-clean.txt exists", False, "Remediate the fixture and capture the clean rescan"))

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
    parser = argparse.ArgumentParser(description="Verify L00-03 secure-git practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
