#!/usr/bin/env python3
"""Grader for L05-05 — Jenkins DevSecOps pipeline (file-based, no live Jenkins needed)."""
import argparse
import re
import sys
from pathlib import Path

SECRET_PAT = re.compile(r"(?i)(DEPLOY_TOKEN\s*=\s*['\"][^$'\"]|password\s*=\s*['\"][^$'\"]|token\s*=\s*['\"][^$'\"]|echo\s+\"?\$?\{?DEPLOY_TOKEN)")
STAGE_WORDS = ("Gitleaks", "SAST", "Trivy", "SBOM", "DAST", "Sign", "Vault")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify L05-05 Jenkins pipeline hardening.")
    parser.add_argument("--target", default="practice", help="Directory containing Jenkinsfile + docker-compose.yml")
    args = parser.parse_args()
    target_dir = Path(args.target)
    checks: list[tuple[str, bool, str]] = []

    compose = target_dir / "docker-compose.yml"
    compose_text = compose.read_text(encoding="utf-8", errors="replace") if compose.is_file() else ""
    checks.append((
        "Task 1 — docker-compose.yml defines a Jenkins service bound to loopback",
        compose.is_file() and "jenkins" in compose_text and "127.0.0.1:8080" in compose_text,
        "Copy starter/docker-compose.yml — needs a jenkins service with - \"127.0.0.1:8080:8080\"",
    ))
    checks.append((
        "Task 1 — host docker.sock mounted and repo mounted at same path (sibling-container pattern)",
        "/var/run/docker.sock" in compose_text and "${REPO_ROOT}:${REPO_ROOT}" in compose_text,
        "Mount /var/run/docker.sock and ${REPO_ROOT}:${REPO_ROOT}:ro so in-Jenkins paths match host paths",
    ))

    jf = target_dir / "Jenkinsfile"
    text = jf.read_text(encoding="utf-8", errors="replace") if jf.is_file() else ""
    if not jf.is_file():
        checks.append(("Task 2 — practice/Jenkinsfile exists", False, f"Copy starter/Jenkinsfile to {jf} then harden it"))
    else:
        missing = [w for w in STAGE_WORDS if w.lower() not in text.lower()]
        checks.append((
            "Task 2 — pipeline has the DevSecOps stages (Gitleaks, SAST, Trivy, SBOM, DAST, Vault, Sign)",
            not missing,
            f"Missing stage(s): {', '.join(missing)} — the pipeline must gate on each control",
        ))
        checks.append((
            "Task 3 — no plaintext secrets; credentials indirection used",
            not SECRET_PAT.search(text) and ("credentials(" in text or "withCredentials" in text or "credentialsId" in text),
            "Remove hardcoded tokens/echoed secrets; use credentials()/withCredentials with a Jenkins credential id",
        ))
        checks.append((
            "Task 3 — immutable image identity (no :latest, build-number/digest tagging)",
            ":latest" not in text and ("$TAG" in text or "BUILD_NUMBER" in text or "sha256" in text.lower()),
            "Drop :latest — tag by BUILD_NUMBER/GIT_COMMIT and/or record the sha256 digest",
        ))
        checks.append((
            "Task 4 — fail-closed scan gate (--exit-code or --error on a security stage)",
            "--exit-code" in text or "--error" in text,
            "Trivy/Semgrep must return non-zero on findings so the build actually fails",
        ))
        checks.append((
            "Task 4 — evidence produced and archived (evidence dir + archiveArtifacts or sha256sum)",
            "archiveArtifacts" in text or ("evidence" in text.lower() and "sha256sum" in text),
            "Write per-stage evidence under evidence/ and archiveArtifacts it in post.always",
        ))
        checks.append((
            "Task 5 — secrets fetched from Vault at runtime (VAULT_ADDR + vault read/kv get), not stored in Jenkins",
            "VAULT_ADDR" in text and re.search(r"vault (kv get|read)", text) is not None,
            "Fetch the deploy secret from Vault (vault kv get …) inside the pipeline — Jenkins only holds the Vault auth credential",
        ))
        checks.append((
            "Task 5 — release is gated by human approval (input step)",
            re.search(r"\binput\b", text) is not None,
            "Add an `input` step before promotion/deploy — a pipeline must not auto-release",
        ))

    passed = 0
    for name, ok, hint in checks:
        if ok:
            passed += 1
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name} — Hint: {hint}")
    print(f"LAB SCORE: {passed}/{len(checks)} PASS")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
