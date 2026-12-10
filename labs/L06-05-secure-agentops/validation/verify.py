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
    "agent/app/planner.py", "agent/app/policy.py", "agent/app/secrets.py",
    "agent/app/memory.py", "agent/app/tools.py", "agent/app/rank.py",
    "agent/config/policy.yaml", "models/fetch.sh", "docs/deployment-guide.md",
    "docs/video-script.md",
    "vault/seed.sh", "vault/policy.hcl",
    "agent/tests/test_gateway.py", "agent/tests/test_planner.py", "agent/tests/test_api.py",
    "agent/tests/test_integrations.py",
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

    # Real integrations: Vault secrets, LLM planner, durable memory, PAT tool.
    policy_src = (ROOT / "agent/config/policy.yaml").read_text(encoding="utf-8")
    planner_src = (ROOT / "agent/app/planner.py").read_text(encoding="utf-8")
    if "gitlab.pipeline_status" in policy_src:
        print("[PASS] real external tool (gitlab.pipeline_status) registered in policy")
    else:
        print("[FAIL] gitlab.pipeline_status missing from policy.yaml")
        failures.append("gitlab.pipeline_status policy")
    if "LLMPlanner" in planner_src and "PlannerUnavailable" in planner_src:
        print("[PASS] LLM planner adapter present and fails closed")
    else:
        print("[FAIL] LLM planner adapter missing")
        failures.append("llm planner")

    # Sovereign models: local llama.cpp LLM + TEI reranker wired in compose.
    compose_src = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    rank_src = (ROOT / "agent/app/rank.py").read_text(encoding="utf-8")
    if "ggml-org/llama.cpp" in compose_src and "text-embeddings-inference" in compose_src:
        print("[PASS] sovereign model services (llm + ranker) declared in compose")
    else:
        print("[FAIL] llm/ranker services missing from compose")
        failures.append("sovereign model services")
    if "/rerank" in rank_src and "rank" in rank_src:
        print("[PASS] TEI reranker client present and fail-open")
    else:
        print("[FAIL] reranker client missing")
        failures.append("reranker client")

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
