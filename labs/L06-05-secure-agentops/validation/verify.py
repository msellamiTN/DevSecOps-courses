#!/usr/bin/env python3
"""Static structure checks plus deterministic unit/security tests."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md", "agent.yaml", "docker-compose.yml", ".env.example",
    "agent/app/auth.py", "agent/app/gateway.py", "agent/app/main.py",
    "agent/app/planner.py", "agent/app/policy.py", "agent/config/policy.yaml",
    "agent/tests/test_gateway.py", "agent/tests/test_planner.py", "agent/tests/test_api.py",
    "security-tests/attack-cases.yaml", "observability/otel/collector.yaml",
    "observability/prometheus/prometheus.yml", "observability/tempo/tempo.yaml",
]


def main() -> int:
    failures = []
    for relative in REQUIRED:
        path = ROOT / relative
        if path.is_file() and path.stat().st_size > 0:
            print(f"[PASS] required file: {relative}")
        else:
            print(f"[FAIL] missing or empty: {relative}")
            failures.append(relative)

    # Verify that the container and runtime policy preserve the expected hardening baseline.
    dockerfile = (ROOT / "agent/Dockerfile").read_text(encoding="utf-8")
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    if "USER 10001:10001" in dockerfile and "read_only: true" in compose and "no-new-privileges:true" in compose and "cap_drop:" in compose:
        print("[PASS] runtime hardening baseline present")
    else:
        print("[FAIL] runtime hardening baseline incomplete")
        failures.append("runtime hardening baseline")

    # Ensure this fixture cannot accidentally be wired to a live banking backend.
    gateway_source = (ROOT / "agent/app/gateway.py").read_text(encoding="utf-8")
    if "SIMULATED_ONLY" in gateway_source and "external_side_effect" in gateway_source:
        print("[PASS] transaction path is explicitly simulation-only")
    else:
        print("[FAIL] simulation-only transaction marker not found")
        failures.append("simulation-only transaction marker")

    print("\n===== UNIT AND SECURITY TESTS =====")
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "agent/tests", "-t", ".", "-v"],
        cwd=ROOT,
        check=False,
    )
    if proc.returncode != 0:
        failures.append("unit/security tests")

    print("\n===== VALIDATION SUMMARY =====")
    if failures:
        print(f"VALIDATION: FAIL ({len(failures)} issue(s))")
        for item in failures:
            print(f" - {item}")
        return 1
    print("VALIDATION: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
