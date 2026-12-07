#!/usr/bin/env python3
"""Local self-practice grader for L05-03 (Release Evidence Pack)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_FILES = [
    "l00-01-readiness.txt",
    "l02-01-triage-summary.md",
    "l04-02-signing-policy.json",
    "l05-01-policy-report.json",
]


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    ev_dir = target_dir / "evidence"

    idx_path = target_dir / "evidence-index.json"
    entries: list[dict] = []
    if idx_path.is_file():
        try:
            data = json.loads(idx_path.read_text(encoding="utf-8"))
            entries = data.get("entries") or []
            checks.append(("Task 1 — evidence-index.json parses with a non-empty entries list", isinstance(entries, list) and len(entries) > 0, "Provide an 'entries' array"))
        except Exception as exc:  # noqa: BLE001
            checks.append(("Task 1 — evidence-index.json parses", False, f"JSON error: {exc}"))
    else:
        checks.append(("Task 1 — practice/evidence-index.json exists", False, f"Copy starter/evidence-index.json to {idx_path}"))

    well_formed = all(
        str(e.get("lab", "")).strip()
        and str(e.get("file", "")).strip()
        and SHA256_RE.match(str(e.get("sha256", "")))
        and str(e.get("description", "")).strip()
        for e in entries
    ) if entries else False
    checks.append(("Task 2 — every entry has lab, file, 64-hex sha256, description", well_formed, "Fill all four fields; sha256 must be lowercase hex of the actual file"))

    bound = bool(entries) and ev_dir.is_dir() and all(
        (ev_dir / str(e.get("file"))).is_file()
        and hashlib.sha256((ev_dir / str(e.get("file"))).read_bytes()).hexdigest() == str(e.get("sha256"))
        for e in entries
    )
    checks.append(("Task 3 — every indexed file exists under practice/evidence/ and its sha256 matches", bound, "Copy the artifact into evidence/ and record `sha256sum` output — a mismatched hash means stale or tampered evidence"))

    indexed = {str(e.get("file")) for e in entries}
    missing = [f for f in REQUIRED_FILES if f not in indexed]
    checks.append(("Task 4 — index covers all four required lab artifacts", not missing, f"missing={missing}"))

    man = target_dir / "manifest.md"
    if man.is_file():
        body = man.read_text(encoding="utf-8", errors="replace")
        checks.append(("Task 5 — manifest.md exists, non-empty, explains the sha256 binding", "sha256" in body and len(body.strip()) > 80, "Summarize what each artifact proves and why the digest binds it"))
    else:
        checks.append(("Task 5 — practice/manifest.md exists", False, f"Write {man}"))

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
    parser = argparse.ArgumentParser(description="Verify L05-03 evidence-pack practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
