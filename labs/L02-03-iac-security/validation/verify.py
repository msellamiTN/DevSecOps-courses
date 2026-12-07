#!/usr/bin/env python3
"""Local self-practice grader for L02-03 (IaC & Kubernetes Security)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    tf = target_dir / "terraform" / "main.tf"
    if tf.is_file():
        tf_text = tf.read_text(encoding="utf-8", errors="replace")
        no_public_cidr = "0.0.0.0/0" not in tf_text
        checks.append(("Task 1 — Terraform main.tf removes 0.0.0.0/0 public ingress", no_public_cidr, "Replace 0.0.0.0/0 with a restricted private CIDR (e.g. 10.20.0.0/16)"))
    else:
        checks.append(("Task 1 — practice/terraform/main.tf exists", False, f"Copy starter/terraform/main.tf to {tf}"))

    k8s = target_dir / "kubernetes" / "deployment.yaml"
    if k8s.is_file():
        k8s_text = k8s.read_text(encoding="utf-8", errors="replace")
        has_non_root = "runAsNonRoot: true" in k8s_text
        no_priv_esc = "allowPrivilegeEscalation: false" in k8s_text
        has_ro_fs = "readOnlyRootFilesystem: true" in k8s_text
        not_privileged = "privileged: true" not in k8s_text
        has_limits = "limits:" in k8s_text and "requests:" in k8s_text
        checks.append(("Task 2 — Kubernetes Deployment enforces runAsNonRoot & no privilege escalation", has_non_root and no_priv_esc and not_privileged, "Set runAsNonRoot: true, allowPrivilegeEscalation: false, and remove privileged: true"))
        checks.append(("Task 2 — Kubernetes Deployment enforces readOnlyRootFilesystem & resource limits", has_ro_fs and has_limits, "Set readOnlyRootFilesystem: true and define resources.requests/limits"))
    else:
        checks.append(("Task 2 — practice/kubernetes/deployment.yaml exists", False, f"Copy starter/kubernetes/deployment.yaml to {k8s}"))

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
    parser = argparse.ArgumentParser(description="Verify L02-03 IaC practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
