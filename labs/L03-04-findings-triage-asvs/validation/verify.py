#!/usr/bin/env python3
"""Local self-practice grader for L03-04 (Findings Triage + OWASP ASVS)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
ASVS_RE = re.compile(r"^V\d+(\.\d+)*$")
SOURCES = {"sast", "sca", "dast"}
DECISIONS = {"fix", "mitigate", "accept", "exception"}


def load_fixture_ids() -> list[str]:
    ids: list[str] = []
    for name in ("sast-findings.json", "sca-findings.json", "dast-findings.json"):
        data = json.loads((LAB_DIR / "fixtures" / name).read_text(encoding="utf-8"))
        ids.extend(f["id"] for f in data["findings"])
    return ids


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    fixture_ids = load_fixture_ids()

    reg_path = target_dir / "findings-register.json"
    entries: list[dict] = []
    if reg_path.is_file():
        try:
            data = json.loads(reg_path.read_text(encoding="utf-8"))
            entries = data.get("findings") or []
            checks.append(("Task 1 — findings-register.json parses with a non-empty findings list", isinstance(entries, list) and len(entries) > 0, "Provide a 'findings' array"))
        except Exception as exc:  # noqa: BLE001
            checks.append(("Task 1 — findings-register.json parses", False, f"JSON error: {exc}"))
    else:
        checks.append(("Task 1 — practice/findings-register.json exists", False, f"Copy starter/findings-register.json to {reg_path}"))

    reg_ids = [str(e.get("id")) for e in entries]
    missing = [i for i in fixture_ids if i not in reg_ids]
    extra = [i for i in reg_ids if i not in fixture_ids]
    checks.append(("Task 2 — register covers every fixture finding exactly (no missing, no invented ids)", not missing and not extra, f"missing={missing} invented={extra}"))

    well_formed = all(
        str(e.get("source")) in SOURCES
        and ASVS_RE.match(str(e.get("asvs", "")))
        and str(e.get("decision")) in DECISIONS
        and str(e.get("evidence", "")).strip()
        for e in entries
    ) if entries else False
    checks.append(("Task 3 — every entry has source, ASVS id (Vx[.y[.z]]), decision, evidence", well_formed, "asvs like 'V5.3.3'; decision in fix|mitigate|accept|exception; evidence = the proof of disposition"))

    justified = all(
        e.get("decision") not in {"accept", "exception"} or len(str(e.get("justification", ""))) >= 20
        for e in entries
    ) if entries else False
    checks.append(("Task 4 — accept/exception decisions carry a written justification (>=20 chars)", justified, "Risk acceptance must be justified; fix/mitigate dispositions don't require it"))

    summary = target_dir / "triage-summary.md"
    if summary.is_file():
        body = summary.read_text(encoding="utf-8", errors="replace")
        checks.append(("Task 5 — triage-summary.md exists, non-empty, references ASVS", "ASVS" in body and len(body.strip()) > 80, "Summarize dispositions per severity and cite the ASVS requirements"))
    else:
        checks.append(("Task 5 — practice/triage-summary.md exists", False, f"Write {summary}"))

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
    parser = argparse.ArgumentParser(description="Verify L03-04 findings-triage practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
