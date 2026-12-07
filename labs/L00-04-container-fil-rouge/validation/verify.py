#!/usr/bin/env python3
"""Local self-practice grader for L00-04 (Fil-Rouge App in a Non-Root Container)."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    df = target_dir / "Dockerfile"
    if df.is_file():
        text = df.read_text(encoding="utf-8", errors="replace")
        checks.append(("Task 1 — Dockerfile exists for the fil-rouge app", "app.py" in text, "Dockerfile must build the starter app.py"))
    else:
        checks.append(("Task 1 — practice/Dockerfile exists", False, f"Copy starter/Dockerfile to {df} and complete it"))
        text = ""

    non_root = bool(re.search(r"USER\s+(?!0|root\b)\S+", text, re.IGNORECASE))
    checks.append(("Task 2 — container runs as a non-root USER", non_root, "Add a USER directive (e.g. USER 10001) — running as root is the default the lab exists to fix"))

    expose = "EXPOSE" in text
    health = "HEALTHCHECK" in text
    checks.append(("Task 2 — EXPOSE + HEALTHCHECK declared", expose and health, "Add EXPOSE 8080 and a HEALTHCHECK hitting /health"))

    ev = target_dir / "run-evidence.txt"
    if ev.is_file():
        body = ev.read_text(encoding="utf-8", errors="replace")
        has_id = bool(re.search(r"uid=(?!0\b)\d+", body))
        has_health = "ok" in body or "healthy" in body
        checks.append(("Task 3 — run-evidence.txt proves non-root runtime + healthy endpoint", has_id and has_health, "Capture `docker exec <c> id` (uid!=0) and a /health or healthy response"))
    else:
        checks.append(("Task 3 — practice/run-evidence.txt exists", False, "Run the container and tee id + curl /health output"))

    if ev.is_file():
        checks.append(("Task 4 — evidence includes cleanup (docker rm/stop)", "docker rm" in body or "docker stop" in body, "End every run with `docker rm -f` and capture it — dangling containers leak state"))
    else:
        checks.append(("Task 4 — cleanup evidence", False, "Capture `docker rm -f <container>` in run-evidence.txt"))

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
    parser = argparse.ArgumentParser(description="Verify L00-04 fil-rouge container practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
