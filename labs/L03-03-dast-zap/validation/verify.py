#!/usr/bin/env python3
"""Local self-practice grader for L03-03 (DAST with OWASP ZAP)."""
from __future__ import annotations

import argparse
import py_compile
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    srv = target_dir / "server.py"
    if srv.is_file():
        src = srv.read_text(encoding="utf-8", errors="replace")
        compiles = True
        try:
            py_compile.compile(str(srv), doraise=True)
        except py_compile.PyCompileError:
            compiles = False
        loopback_only = "127.0.0.1" in src and "0.0.0.0" not in src
        escapes_html = "html.escape" in src or "from html import escape" in src
        has_headers = "X-Content-Type-Options" in src and ("X-Frame-Options" in src or "Content-Security-Policy" in src)
        checks.append(("Task 1 — practice/server.py compiles and stays bound to 127.0.0.1", compiles and loopback_only, "Keep HTTPServer bound to 127.0.0.1"))
        checks.append(("Task 2 — practice/server.py escapes reflected input with html.escape", escapes_html, "Use html.escape(name, quote=True) before rendering HTML"))
        checks.append(("Task 2 — practice/server.py sends baseline security headers", has_headers, "Send X-Content-Type-Options and X-Frame-Options / Content-Security-Policy"))
    else:
        checks.append(("Task 1 — practice/server.py exists", False, f"Copy app/vulnerable_server.py to {srv}"))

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
    parser = argparse.ArgumentParser(description="Verify L03-03 DAST practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
