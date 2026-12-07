#!/usr/bin/env python3
"""Local self-practice grader for L01-03 (Vault Application Integration)."""
from __future__ import annotations

import argparse
import py_compile
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
LEAK_RE = re.compile(r"(hvs\.[A-Za-z0-9_-]{10,}|password=(?!\[REDACTED\])\S+)")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    app_py = target_dir / "app.py"
    if app_py.is_file():
        src = app_py.read_text(encoding="utf-8", errors="replace")
        compiles = True
        try:
            py_compile.compile(str(app_py), doraise=True)
        except py_compile.PyCompileError:
            compiles = False
        has_login = "/v1/auth/approle/login" in src
        has_revoke = "/v1/auth/token/revoke-self" in src
        no_todo = "NotImplementedError" not in src
        checks.append(("Task 1 — practice/app.py compiles and implements AppRole login + revoke-self", compiles and has_login and has_revoke and no_todo, "Implement /v1/auth/approle/login, KV v2 read, and /v1/auth/token/revoke-self in practice/app.py"))
    else:
        checks.append(("Task 1 — practice/app.py exists", False, f"Copy starter/app.py.template to {app_py} and complete TODOs"))

    out_txt = target_dir / "app-output.txt"
    if out_txt.is_file():
        out = out_txt.read_text(encoding="utf-8", errors="replace")
        has_markers = all(m in out for m in ("APPROLE_LOGIN: PASS", "KV_V2_READ: PASS", "TOKEN_REVOKE: PASS", "Database password: [REDACTED]"))
        no_leak = not bool(LEAK_RE.search(out))
        checks.append(("Task 2 — app-output.txt records PASS markers and [REDACTED] password", has_markers, "Run the app container and save output to practice/app-output.txt"))
        checks.append(("Task 2 — app-output.txt contains no leaked token or password", no_leak, "Ensure client_token and raw password are never printed"))
    else:
        checks.append(("Task 2 — practice/app-output.txt exists", False, f"Missing {out_txt}"))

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
    parser = argparse.ArgumentParser(description="Verify L01-03 practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
