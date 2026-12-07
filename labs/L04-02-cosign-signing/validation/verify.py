#!/usr/bin/env python3
"""Local self-practice grader for L04-02 (Cosign Signing & Identity Policy)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    pol = target_dir / "signing-policy.json"
    if pol.is_file():
        try:
            doc = json.loads(pol.read_text(encoding="utf-8"))
            digest = str(doc.get("artifact_sha256", "")).removeprefix("sha256:")
            ident = str(doc.get("certificate_identity", ""))
            issuer = str(doc.get("certificate_oidc_issuer", ""))
            ok_digest = bool(HEX64.match(digest))
            ok_ident = bool(ident) and "*" not in ident and "https://" in ident
            ok_issuer = issuer == "https://token.actions.githubusercontent.com"
            checks.append(("Task 1 — signing-policy.json pins exact 64-hex SHA-256", ok_digest, "Set artifact_sha256 to a 64-char lowercase hex SHA-256"))
            checks.append(("Task 1 — signing-policy.json constrains exact OIDC identity & issuer (no wildcards)", ok_ident and ok_issuer, "Set exact certificate_identity (no '*') and certificate_oidc_issuer"))
        except json.JSONDecodeError as exc:
            checks.append(("Task 1 — signing-policy.json is valid JSON", False, str(exc)))
    else:
        checks.append(("Task 1 — practice/signing-policy.json exists", False, f"Create {pol}"))

    ev = target_dir / "verification-evidence.txt"
    if ev.is_file():
        txt = ev.read_text(encoding="utf-8", errors="replace")
        has_ok = "Verified OK" in txt
        no_key = "BEGIN " not in txt and "PRIVATE KEY" not in txt
        checks.append(("Task 2 — verification-evidence.txt records 'Verified OK' without private key material", has_ok and no_key, "Save sanitized cosign verify-blob output to practice/verification-evidence.txt"))
    else:
        checks.append(("Task 2 — practice/verification-evidence.txt exists", False, f"Missing {ev}"))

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
    parser = argparse.ArgumentParser(description="Verify L04-02 signing practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
