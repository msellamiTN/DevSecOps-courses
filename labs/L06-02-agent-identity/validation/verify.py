#!/usr/bin/env python3
"""Local self-practice grader for L06-02 (Agent Identity & Short-Lived Secrets)."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    pol = target_dir / "agent-reviewer.hcl"
    if pol.is_file():
        text = pol.read_text(encoding="utf-8", errors="replace")
        checks.append(("Task 1 — agent-reviewer.hcl exists and grants read to secret/data/d2-app/ci", "secret/data/d2-app/ci" in text and '"read"' in text, "Policy must allow capabilities=[\"read\"] on the agent's CI path"))
    else:
        checks.append(("Task 1 — practice/agent-reviewer.hcl exists", False, f"Copy starter/agent-reviewer.hcl to {pol}"))
        text = ""

    path_blocks = re.findall(r'path\s+"([^"]+)"', text)
    too_broad = any(p != "secret/data/d2-app/ci" for p in path_blocks)
    checks.append(("Task 2 — deny-by-default: the CI path is the ONLY path granted", path_blocks and not too_broad, f"Remove extra path blocks {sorted(set(p for p in path_blocks if p != 'secret/data/d2-app/ci'))} — anything unlisted is denied anyway"))

    cfg = target_dir / "approle-config.txt"
    if cfg.is_file():
        body = cfg.read_text(encoding="utf-8", errors="replace")
        ok = "agent-reviewer" in body and re.search(r"token_ttl\s*=?\s*15m", body)
        checks.append(("Task 3 — approle-config.txt shows dedicated role with 15m token TTL", bool(ok), "Capture `vault write auth/approle/role/agent-reviewer token_policies=... token_ttl=15m`"))
    else:
        checks.append(("Task 3 — practice/approle-config.txt exists", False, "Capture the AppRole creation and read-back"))

    deny = target_dir / "deny-evidence.txt"
    if deny.is_file():
        body = deny.read_text(encoding="utf-8", errors="replace")
        ok = ("403" in body or "permission denied" in body.lower()) and len(body.strip()) > 15
        checks.append(("Task 4 — deny-evidence.txt proves the agent CANNOT read prod secrets", ok, "Attempt `vault kv get secret/d2-app/prod` with the agent token — capture the 403"))
    else:
        checks.append(("Task 4 — practice/deny-evidence.txt exists", False, "Capture the denied prod-path read"))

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
    parser = argparse.ArgumentParser(description="Verify L06-02 agent-identity practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
