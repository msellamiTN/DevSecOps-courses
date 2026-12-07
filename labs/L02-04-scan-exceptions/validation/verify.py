#!/usr/bin/env python3
"""Local self-practice grader for L02-04 (Scan Exception Governance)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,}$")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    report_path = LAB_DIR / "fixtures" / "scan-report.json"
    findings = {f["id"]: f for f in json.loads(report_path.read_text(encoding="utf-8"))["findings"]}

    exc_path = target_dir / "exceptions.json"
    entries: list[dict] = []
    if exc_path.is_file():
        try:
            data = json.loads(exc_path.read_text(encoding="utf-8"))
            entries = data.get("exceptions") or []
            checks.append(("Task 1 — exceptions.json parses and contains an exceptions list", isinstance(entries, list) and len(entries) > 0, "Provide a non-empty 'exceptions' array"))
        except Exception as exc:  # noqa: BLE001
            checks.append(("Task 1 — exceptions.json parses", False, f"JSON error: {exc}"))
    else:
        checks.append(("Task 1 — practice/exceptions.json exists", False, f"Copy starter/exceptions.json to {exc_path} and complete it"))

    well_formed = all(
        CVE_RE.match(str(e.get("id", "")))
        and len(str(e.get("justification", ""))) >= 20
        and re.match(r"^\d{4}-\d{2}-\d{2}$", str(e.get("expires", "")))
        and str(e.get("approver", "")).strip()
        for e in entries
    ) if entries else False
    checks.append(("Task 2 — every exception has CVE id, justification (>=20 chars), ISO expiry, approver", well_formed, "Fill all four fields on every entry; an exception without justification or approval is not auditable"))

    not_expired = all(
        date.fromisoformat(str(e["expires"])) > date.today()
        for e in entries
        if re.match(r"^\d{4}-\d{2}-\d{2}$", str(e.get("expires", "")))
    ) if entries else False
    checks.append(("Task 3 — no exception is expired (fail-closed on stale risk acceptance)", not_expired, "An expired exception must be renewed or removed — the gate must fail on it"))

    known_ids = all(str(e.get("id")) in findings for e in entries) if entries else False
    checks.append(("Task 4 — every excepted id exists in the scan report", known_ids, "You cannot except a finding that does not exist; use ids from fixtures/scan-report.json"))

    triage = target_dir / "triage-note.md"
    excepted = {str(e.get("id")) for e in entries}
    uncovered = [fid for fid, f in findings.items() if f["severity"] == "CRITICAL" and fid not in excepted]
    if triage.is_file():
        body = triage.read_text(encoding="utf-8", errors="replace")
        covered = all(fid in body for fid in uncovered)
        checks.append(("Task 5 — every non-excepted CRITICAL finding is dispositioned in triage-note.md", covered and bool(body.strip()), f"Add a decision line for: {', '.join(uncovered) or 'none'}"))
    else:
        checks.append(("Task 5 — practice/triage-note.md exists", False, f"Write {triage} covering: {', '.join(uncovered) or 'none'}"))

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
    parser = argparse.ArgumentParser(description="Verify L02-04 scan-exception practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
