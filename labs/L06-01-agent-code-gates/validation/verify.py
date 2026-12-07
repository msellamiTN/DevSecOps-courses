#!/usr/bin/env python3
"""Local self-practice grader for L06-01 (Agent-Generated Code Gates)."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    wf = target_dir / "agent-pr.yml"
    if wf.is_file():
        text = wf.read_text(encoding="utf-8", errors="replace")
        checks.append(("Task 1 — agent-pr.yml exists and triggers on pull_request", "pull_request" in text, "Workflow must trigger on PRs"))
    else:
        checks.append(("Task 1 — practice/agent-pr.yml exists", False, f"Copy starter/agent-pr.yml to {wf}"))
        text = ""

    checks.append(("Task 2 — gates run only for agent-generated PRs (label condition)", "agent-generated" in text and "labels" in text, "Gate on `contains(...labels.*.name, 'agent-generated')` — human PRs shouldn't pay the agent tax"))

    scans = all(s in text for s in ("semgrep", "gitleaks", "pip-audit"))
    checks.append(("Task 3 — all three scans required: semgrep + gitleaks + pip-audit", scans, "Agent code gets no free pass: SAST + secrets + SCA all run"))

    checks.append(("Task 4 — explicit permissions block, least privilege", "permissions:" in text, "Declare `permissions:` (e.g. contents: read) — agent tokens never get write-all; write scopes belong on branches, not main"))

    co = target_dir / "CODEOWNERS"
    if co.is_file():
        body = co.read_text(encoding="utf-8", errors="replace")
        ok = bool(re.search(r"^\s*[^#\s].*@", body, re.MULTILINE))
        checks.append(("Task 5 — CODEOWNERS requires a human reviewer", ok, "Add an owner rule like `* @human-reviewer` — an agent PR must have human sign-off"))
    else:
        checks.append(("Task 5 — practice/CODEOWNERS exists", False, "Create CODEOWNERS requiring a human reviewer"))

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
    parser = argparse.ArgumentParser(description="Verify L06-01 agent-code-gates practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
