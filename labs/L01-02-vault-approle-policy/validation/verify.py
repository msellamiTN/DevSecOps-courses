#!/usr/bin/env python3
"""Local self-practice grader for L01-02 (Vault AppRole & Least-Privilege Policy)."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
TOKEN_RE = re.compile(r"(hvs\.[A-Za-z0-9_-]{10,}|secret_id[\"']?\s*[:=]\s*[\"'][0-9a-f-]{12,})")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    hcl = target_dir / "app-read.hcl"
    if hcl.is_file():
        text = hcl.read_text(encoding="utf-8", errors="replace")
        has_exact_path = 'secret/data/securebank/db' in text
        has_read_only = '"read"' in text and '"write"' not in text and '"sudo"' not in text and '"delete"' not in text
        no_wildcard = 'secret/*' not in text and 'secret/data/*' not in text
        checks.append(("Task 1 — app-read.hcl grants read to exact KV v2 path secret/data/securebank/db", has_exact_path and has_read_only, 'Use `path "secret/data/securebank/db" { capabilities = ["read"] }`'))
        checks.append(("Task 1 — app-read.hcl avoids wildcard paths", no_wildcard, "Remove wildcard `*` from policy path"))
    else:
        checks.append(("Task 1 — practice/app-read.hcl exists", False, f"Create {hcl}"))

    val_out = target_dir / "validation-output.txt"
    if val_out.is_file():
        out = val_out.read_text(encoding="utf-8", errors="replace")
        has_pass = "RESULT: APPROLE LEAST-PRIVILEGE VALIDATION PASS" in out
        no_leak = not bool(TOKEN_RE.search(out))
        checks.append(("Task 2 — validation-output.txt records APPROLE LEAST-PRIVILEGE VALIDATION PASS", has_pass, "Run validate-approle.sh and save output to practice/validation-output.txt"))
        checks.append(("Task 2 — validation-output.txt does not leak tokens or SecretIDs", no_leak, "Redact any hvs.* tokens or secret_id values"))
    else:
        checks.append(("Task 2 — practice/validation-output.txt exists", False, f"Missing {val_out}"))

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
    parser = argparse.ArgumentParser(description="Verify L01-02 practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
