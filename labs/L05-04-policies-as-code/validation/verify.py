#!/usr/bin/env python3
"""Local self-practice grader for L05-04 (Policies as Code — OPA/Conftest)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    rego = target_dir / "policy" / "securebank.rego"
    if rego.is_file():
        text = rego.read_text(encoding="utf-8", errors="replace")
        checks.append(("Task 1 — policy/securebank.rego exists with package + deny rules", "package" in text and "deny" in text, "Rego file needs a package and at least one deny rule"))
    else:
        checks.append(("Task 1 — practice/policy/securebank.rego exists", False, f"Copy starter/policy/securebank.rego to {rego}"))
        text = ""

    checks.append(("Task 2 — policy denies non-digest-pinned images", "@sha256" in text, "Add a deny rule firing when image lacks '@sha256:'"))
    checks.append(("Task 2 — policy denies privileged containers", "privileged" in text, "Add a deny rule on securityContext.privileged"))

    rep = target_dir / "conftest-report.json"
    if rep.is_file():
        try:
            data = json.loads(rep.read_text(encoding="utf-8"))
            fails = sum(len(f.get("failures", [])) for f in data if isinstance(f, dict))
            checks.append(("Task 3 — conftest-report.json shows >=1 violations on the insecure fixture", fails >= 1, "Run `conftest test fixtures/insecure-deployment.yaml -p policy --output json` and capture it"))
        except Exception as exc:  # noqa: BLE001
            checks.append(("Task 3 — conftest-report.json parses", False, f"JSON error: {exc}"))
    else:
        checks.append(("Task 3 — practice/conftest-report.json exists", False, "Capture the conftest run against the insecure deployment"))

    okfile = target_dir / "conftest-pass.txt"
    if okfile.is_file():
        body = okfile.read_text(encoding="utf-8", errors="replace")
        ok = "passed" in body or "0 failures" in body
        checks.append(("Task 4 — conftest-pass.txt shows the secure fixture passes the same policy", ok, "Run conftest on fixtures/secure-deployment.yaml — expect all rules pass"))
    else:
        checks.append(("Task 4 — practice/conftest-pass.txt exists", False, "Capture the passing run on the secure deployment"))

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
    parser = argparse.ArgumentParser(description="Verify L05-04 policies-as-code practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
