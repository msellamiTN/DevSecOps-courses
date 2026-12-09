#!/usr/bin/env python3
"""Local self-practice grader for L01-04 (Dynamic Database Secrets)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    role = target_dir / "database-role.sql"
    role_text = role.read_text(encoding="utf-8", errors="replace") if role.is_file() else ""
    normalized = re.sub(r"\s+", "", role_text).lower()
    has_templates = all(token in normalized for token in ("{{name}}", "{{password}}", "{{expiration}}"))
    has_expiry = "validuntil'{{expiration}}'" in normalized or "validuntil'{{expiration}}';" in normalized
    checks.append((
        "Task 1 — role template uses Vault variables and PostgreSQL VALID UNTIL",
        has_templates and has_expiry,
        "Use {{name}}, {{password}} and VALID UNTIL '{{expiration}}' in CREATE ROLE.",
    ))

    summary = target_dir / "dynamic-creds-summary.json"
    if summary.is_file():
        try:
            data = json.loads(summary.read_text(encoding="utf-8"))
            username_prefix = str(data.get("username_prefix", ""))
            ttl = data.get("lease_duration", 0)
            ok = (
                username_prefix == "v-"
                and data.get("lease_id_present") is True
                and data.get("password_persisted") is False
                and isinstance(ttl, int)
                and ttl > 0
            )
            checks.append((
                "Task 2 — sanitized summary proves a live dynamic lease without storing credentials",
                ok,
                "Record username_prefix=v-, lease_id_present=true, positive lease_duration and password_persisted=false.",
            ))
        except (OSError, json.JSONDecodeError) as exc:
            checks.append(("Task 2 — dynamic-creds-summary.json parses", False, f"Invalid JSON: {exc}"))
    else:
        checks.append((
            "Task 2 — dynamic-creds-summary.json exists",
            False,
            "Create a sanitized metadata summary; never store the raw Vault response in Git.",
        ))

    rev = target_dir / "revoke-evidence.txt"
    body = rev.read_text(encoding="utf-8", errors="replace") if rev.is_file() else ""
    revoke_ok = (
        "LEASE_REVOKE=PASS" in body
        and "POST_REVOKE_AUTH=DENIED" in body
        and "ROLE_REMOVED=PASS" in body
        and "POSTGRES_ERROR=AUTHENTICATION_DENIED" in body
    )
    checks.append((
        "Task 3 — lease revocation removes the PostgreSQL role and authentication is denied",
        revoke_ok,
        "Prove successful lease revoke, failed post-revoke login and role absence.",
    ))

    revocation = target_dir / "revocation-statements.sql"
    revocation_text = revocation.read_text(encoding="utf-8", errors="replace") if revocation.is_file() else ""
    normalized_revocation = re.sub(r"\s+", "", revocation_text).lower()
    safe_revocation = (
        re.search(r'dropownedby"?\{\{name\}\}"?', normalized_revocation) is not None
        and re.search(r'droprole"?\{\{name\}\}"?', normalized_revocation) is not None
    )

    read_only = (
        "GRANT SELECT ON TABLE ACCOUNTS" in role_text.upper()
        and not re.search(r"\bGRANT\s+(ALL|INSERT|UPDATE|DELETE)\b", role_text, re.IGNORECASE)
    )
    checks.append((
        "Task 4 — SELECT-only privilege and dependency-safe role revocation",
        read_only and safe_revocation,
        "Grant SELECT only, then use DROP OWNED BY {{name}} before DROP ROLE {{name}}.",
    ))

    api = target_dir / "api" / "app.py"
    api_text = api.read_text(encoding="utf-8", errors="replace") if api.is_file() else ""
    checks.append((
        "Task 5 — API fetches dynamic creds from Vault (database/creds call + X-Vault-Token header)",
        api.is_file() and "database/creds" in api_text and "X-Vault-Token" in api_text,
        "practice/api/app.py must call /v1/database/creds/<role> with the X-Vault-Token header",
    ))
    checks.append((
        "Task 5 — API consumes Postgres with those creds (psycopg2 connect on the returned user/pass)",
        "psycopg2" in api_text and re.search(r"connect\(", api_text) is not None
        and "username" in api_text and "password" in api_text,
        "Use psycopg2.connect(user=creds['username'], password=creds['password']) — the dynamic creds must drive the DB session",
    ))
    checks.append((
        "Task 5 — Vault token comes from the environment, never a literal",
        api.is_file() and re.search(r"os\.environ", api_text) is not None
        and not re.search(r"VAULT_TOKEN\s*=\s*['\"][^$'\"]", api_text),
        "Read VAULT_TOKEN via os.environ — a baked-in token defeats the whole point of dynamic secrets",
    ))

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
    parser.add_argument("--target", default="practice", help="Target directory, relative to this lab or absolute")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
