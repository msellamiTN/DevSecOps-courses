#!/usr/bin/env python3
"""Local self-practice grader for L01-01 (Vault Deployment)."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
TOKEN_RE = re.compile(r"(hvs\.[A-Za-z0-9_-]{10,}|VAULT_DEV_ROOT_TOKEN_ID=[A-Za-z0-9]{8,})")


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    compose_txt = target_dir / "compose-check.txt"
    if compose_txt.is_file():
        txt = compose_txt.read_text(encoding="utf-8", errors="replace")
        has_loopback = "127.0.0.1" in txt and "8200" in txt
        has_secret = bool(TOKEN_RE.search(txt))
        checks.append(("Task 1 — compose-check.txt verifies loopback 127.0.0.1:8200 binding", has_loopback, "Save `docker compose config` output to practice/compose-check.txt"))
        checks.append(("Task 1 — compose-check.txt has no leaked root token", not has_secret, "Redact any VAULT_DEV_ROOT_TOKEN_ID value"))
    else:
        checks.append(("Task 1 — practice/compose-check.txt exists", False, f"Missing {compose_txt}"))

    status_txt = target_dir / "vault-status.txt"
    if status_txt.is_file():
        st = status_txt.read_text(encoding="utf-8", errors="replace")
        has_unsealed = "Initialized" in st and "true" in st and "Sealed" in st and "false" in st
        has_gitignore = ".env" in st
        has_secret = bool(TOKEN_RE.search(st))
        checks.append(("Task 2 — vault-status.txt confirms initialized=true, sealed=false, and .env ignored", has_unsealed and has_gitignore, "Save `vault status` and `git check-ignore -v .env` to practice/vault-status.txt"))
        checks.append(("Task 2 — vault-status.txt has no leaked root token", not has_secret, "Redact any token values"))
    else:
        checks.append(("Task 2 — practice/vault-status.txt exists", False, f"Missing {status_txt}"))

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
    parser = argparse.ArgumentParser(description="Verify L01-01 practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
