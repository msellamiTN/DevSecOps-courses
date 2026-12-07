#!/usr/bin/env python3
"""Local self-practice grader for L02-02 (Container Hardening)."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    df = target_dir / "Dockerfile"
    if not df.is_file():
        print(f"[FAIL] Task 1 — {df} exists — Hint: Copy starter/Dockerfile to practice/Dockerfile")
        print("LAB SCORE: 0/1 PASS")
        return 1

    text = df.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]

    from_lines = [ln for ln in lines if ln.upper().startswith("FROM ")]
    has_digest = bool(from_lines) and all("@sha256:" in ln for ln in from_lines)
    checks.append(("Task 1 — Base image pinned by @sha256 digest", has_digest, "Pin FROM image using @sha256:<64-hex>"))

    user_lines = [ln for ln in lines if ln.upper().startswith("USER ")]
    non_root = bool(user_lines) and not any(
        ln.split(None, 1)[1].strip() in ("0", "0:0", "root", "root:root") for ln in user_lines
    )
    checks.append(("Task 2 — Non-root USER configured", non_root, "Add `USER 10001:10001` (or another non-root UID:GID)"))

    has_chown = any(ln.upper().startswith("COPY ") and "--chown=" in ln for ln in lines)
    checks.append(("Task 2 — COPY sets explicit non-root ownership (--chown)", has_chown, "Use `COPY --chown=10001:10001 app.py /app/app.py`"))

    has_health = any(ln.upper().startswith("HEALTHCHECK ") for ln in lines)
    checks.append(("Task 3 — HEALTHCHECK instruction defined", has_health, "Add a HEALTHCHECK probing http://127.0.0.1:8080/health"))

    no_secrets = not bool(re.search(r"(PASSWORD|SECRET|TOKEN|API_KEY)\s*=\s*\S+", text, re.IGNORECASE))
    checks.append(("Task 3 — No embedded secret ENV/ARG values", no_secrets, "Remove any hardcoded credentials from Dockerfile"))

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
    parser = argparse.ArgumentParser(description="Verify L02-02 Dockerfile hardening.")
    parser.add_argument("--target", default="practice", help="Target directory containing Dockerfile")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
