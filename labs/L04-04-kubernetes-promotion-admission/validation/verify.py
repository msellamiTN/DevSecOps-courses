#!/usr/bin/env python3
"""Local self-practice grader for L04-04 (Kubernetes Promotion Admission)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent

REQUIRED_ANNOTATIONS = (
    "supplychain.data2ai.io/promotion-request-uid",
    "supplychain.data2ai.io/resource",
    "supplychain.data2ai.io/idempotency-key",
    "supplychain.data2ai.io/request-sha256",
    "supplychain.data2ai.io/fencing-token",
    "supplychain.data2ai.io/artifact-digest",
)


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    dep = target_dir / "deployment-probe.yaml"

    if dep.is_file():
        text = dep.read_text(encoding="utf-8", errors="replace")
        has_ns = "namespace: supply-chain-system" in text
        has_ann = all(ann in text for ann in REQUIRED_ANNOTATIONS)
        has_digest = "@sha256:" in text
        checks.append(("Task 1 — deployment-probe.yaml targets namespace supply-chain-system", has_ns, "Set metadata.namespace: supply-chain-system"))
        checks.append(("Task 2 — deployment-probe.yaml includes all 6 promotion fencing annotations", has_ann, f"Include annotations: {', '.join(REQUIRED_ANNOTATIONS)}"))
        checks.append(("Task 2 — deployment-probe.yaml pins container image by @sha256 digest", has_digest, "Use an immutable @sha256:<64-hex> image reference"))
    else:
        checks.append(("Task 1 — practice/deployment-probe.yaml exists", False, f"Create {dep}"))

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
    parser = argparse.ArgumentParser(description="Verify L04-04 Kubernetes admission practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
