#!/usr/bin/env python3
"""Local self-practice grader for L01-04 (Dynamic Database Secrets)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
REVOKE_MARKERS = ("Revoked lease", "lease revoke", "does not exist", "permission denied", "Success!")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    role = target_dir / "database-role.sql"
    if role.is_file():
        text = role.read_text(encoding="utf-8", errors="replace")
        ok = ("{{name}}" in text or "{{ name }}" in text) and "{{password}}" in text.replace(" ", "")
        ok = ok and "VALID UNTIL" in text.upper() and "{{expiration}}" in text.replace(" ", "")
        checks.append(("Task 1 — database-role.sql uses Vault templating WITH VALID UNTIL expiration", ok, "creation_statements must contain {{name}}, {{password}} AND VALID UNTIL '{{expiration}}'"))
    else:
        checks.append(("Task 1 — practice/database-role.sql exists", False, f"Copy starter/database-role.sql to {role} and add VALID UNTIL templating"))

    creds = target_dir / "dynamic-creds.json"
    if creds.is_file():
        try:
            data = json.loads(creds.read_text(encoding="utf-8"))
            user = str(data.get("data", {}).get("username", ""))
            lease_id = str(data.get("lease_id", ""))
            ttl = data.get("lease_duration", 0)
            ok = user.startswith("v-") and lease_id and isinstance(ttl, int) and ttl > 0
            checks.append(("Task 2 — dynamic-creds.json shows a generated v-* username + live lease", ok, "Capture `vault read -format=json database/creds/<role>` — username must be Vault-generated (v-...), lease_id non-empty, lease_duration>0"))
        except Exception as exc:  # noqa: BLE001
            checks.append(("Task 2 — dynamic-creds.json parses", False, f"JSON error: {exc}"))
    else:
        checks.append(("Task 2 — practice/dynamic-creds.json exists", False, "Read a dynamic credential and save the JSON"))

    rev = target_dir / "revoke-evidence.txt"
    if rev.is_file():
        body = rev.read_text(encoding="utf-8", errors="replace")
        ok = any(m in body for m in REVOKE_MARKERS) and len(body.strip()) > 20
        checks.append(("Task 3 — revoke-evidence.txt shows lease revocation AND post-revoke denial", ok, "Capture `vault lease revoke <id>` AND the psql failure proving the credential is dead"))
    else:
        checks.append(("Task 3 — practice/revoke-evidence.txt exists", False, "Revoke the lease and capture the follow-on access denial"))

    checks.append(("Task 4 — evidence shows read-only scope (SELECT-only statements)", role.is_file() and "GRANT SELECT" in role.read_text(encoding="utf-8", errors="replace").upper() and "GRANT ALL" not in role.read_text(encoding="utf-8", errors="replace").upper(), "Role must grant SELECT only — a dynamic credential must also be least-privilege"))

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
    parser = argparse.ArgumentParser(description="Verify L01-04 dynamic-secrets practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
