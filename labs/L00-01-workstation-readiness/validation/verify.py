#!/usr/bin/env python3
"""Local self-practice grader for L00-01 (Workstation Readiness)."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
SECRET_PATTERN = re.compile(r"(AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|VAULT_DEV_ROOT_TOKEN_ID\s*=)")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    report = target_dir / "readiness-report.txt"
    if report.is_file():
        text = report.read_text(encoding="utf-8", errors="replace")
        has_pass = "PREFLIGHT: PASS" in text
        has_tools = all(tok in text for tok in ("git version", "Docker version", "Docker Compose"))
        has_secret = bool(SECRET_PATTERN.search(text))
        checks.append(("Task 1 — readiness-report.txt exists and passed preflight", has_pass and has_tools, "Run preflight.sh and redirect output to practice/readiness-report.txt"))
        checks.append(("Task 1 — readiness-report.txt contains no sensitive tokens", not has_secret, "Remove any secret or token material from readiness-report.txt"))
    else:
        checks.append(("Task 1 — readiness-report.txt exists", False, f"Missing {report}"))

    custom = target_dir / "preflight-custom.sh"
    if custom.is_file():
        script_text = custom.read_text(encoding="utf-8", errors="replace")
        has_shebang = script_text.lstrip().startswith("#!/")
        has_check = "command -v" in script_text or "which " in script_text or "Get-Command" in script_text
        has_exit = "exit " in script_text
        checks.append(("Task 2 — preflight-custom.sh has shebang, tool check, and exit status", has_shebang and has_check and has_exit, "Ensure preflight-custom.sh starts with #!/usr/bin/env bash, uses command -v, and exits non-zero on failure"))
    else:
        checks.append(("Task 2 — preflight-custom.sh exists", False, f"Missing {custom}"))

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
    parser = argparse.ArgumentParser(description="Verify L00-01 practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory relative to lab root or absolute path")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
