#!/usr/bin/env python3
"""Local self-practice grader for L03-01 (SAST with Semgrep)."""
from __future__ import annotations

import argparse
import py_compile
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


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
        uses_escape = "html.escape" in src or "from html import escape" in src
        raw_interp = bool(re.search(r'f["\']<html>.*\{display_name\}.*["\']', src))
        checks.append(("Task 1 — practice/app.py compiles and escapes HTML output", compiles and uses_escape and not raw_interp, "Use `html.escape(display_name, quote=True)` in practice/app.py"))
    else:
        checks.append(("Task 1 — practice/app.py exists", False, f"Copy fixtures/vulnerable_app.py to {app_py}"))

    rules_yml = target_dir / "python-security.yml"
    if rules_yml.is_file():
        rtext = rules_yml.read_text(encoding="utf-8", errors="replace")
        rule_count = len(re.findall(r"^\s*-\s+id:\s+\S+", rtext, re.MULTILINE))
        checks.append(("Task 2 — practice/python-security.yml defines >= 2 Semgrep rules", rule_count >= 2, "Add a second rule (e.g., unsafe subprocess/eval) to practice/python-security.yml"))
    else:
        checks.append(("Task 2 — practice/python-security.yml exists", False, f"Copy rules/python-security.yml to {rules_yml}"))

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
    parser = argparse.ArgumentParser(description="Verify L03-01 SAST practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
