#!/usr/bin/env python3
"""Local self-practice grader for L02-01 (Container & Filesystem Scanning)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    for fname, label in (
        ("image-vulnerabilities.json", "Task 1 — image-vulnerabilities.json is valid Trivy JSON"),
        ("filesystem.json", "Task 1 — filesystem.json is valid Trivy JSON"),
    ):
        fpath = target_dir / fname
        if fpath.is_file():
            try:
                doc = json.loads(fpath.read_text(encoding="utf-8"))
                ok = isinstance(doc, dict) and "Results" in doc
                checks.append((label, ok, f"Regenerate {fname} with `trivy ... --format json --output ...`"))
            except json.JSONDecodeError as exc:
                checks.append((label, False, f"Invalid JSON in {fname}: {exc}"))
        else:
            checks.append((label, False, f"Missing {fpath}"))

    triage = target_dir / "triage-summary.md"
    if triage.is_file():
        text = triage.read_text(encoding="utf-8", errors="replace")
        has_content = len(text.strip()) >= 40 and "FAKE-TRAINING" not in text
        checks.append(("Task 2 — triage-summary.md documents findings without raw secret values", has_content, "Write a concise triage summary in practice/triage-summary.md without copying secret values"))
    else:
        checks.append(("Task 2 — practice/triage-summary.md exists", False, f"Create {triage}"))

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
    parser = argparse.ArgumentParser(description="Verify L02-01 practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
