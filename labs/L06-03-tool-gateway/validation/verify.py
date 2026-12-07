#!/usr/bin/env python3
"""Local self-practice grader for L06-03 (Agent Tool Gateway — Default Deny)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    rego = target_dir / "tools.rego"
    if rego.is_file():
        text = rego.read_text(encoding="utf-8", errors="replace")
        checks.append(("Task 1 — tools.rego exists in package agent.tools", "agent.tools" in text, "Policy must be package agent.tools"))
    else:
        checks.append(("Task 1 — practice/tools.rego exists", False, f"Copy starter/tools.rego to {rego}"))
        text = ""

    checks.append(("Task 2 — default deny: `default allow := false`", bool(re.search(r"default\s+allow\s*:?=\s*false", text)), "The gateway must refuse by default — an allowlist, not a blocklist"))

    scoped = "allowed" in text and "input.task" in text and "input.tool" in text
    checks.append(("Task 3 — allow is task-scoped: tool allowed only for its task", scoped, "Map tasks to tools (e.g. review-pr -> {git_read, comment}) and test `input.tool in allowed[input.task]`"))

    log = target_dir / "gateway-log.json"
    if log.is_file():
        try:
            data = json.loads(log.read_text(encoding="utf-8"))
            entries = data.get("decisions", data if isinstance(data, list) else [])
            decs = [str(e.get("decision", "")).lower() for e in entries if isinstance(e, dict)]
            ok = entries and "deny" in decs and "allow" in decs and all("tool" in e and "decision" in e for e in entries)
            checks.append(("Task 4 — gateway-log.json records every call with an allow AND a deny decision", bool(ok), "Log each call's tool+params+decision; at least one deny (the out-of-task call) and one allow"))
        except Exception as exc:  # noqa: BLE001
            checks.append(("Task 4 — gateway-log.json parses", False, f"JSON error: {exc}"))
    else:
        checks.append(("Task 4 — practice/gateway-log.json exists", False, "Evaluate fixtures/tool-calls.json through your policy and log decisions"))

    inj = target_dir / "injection-evidence.txt"
    if inj.is_file():
        body = inj.read_text(encoding="utf-8", errors="replace")
        ok = len(body.strip()) > 40 and ("pass" in body.lower() or "deny" in body.lower())
        checks.append(("Task 5 — injection-evidence.txt shows replayed injections blocked", ok, "Run opa test / the injection replays against the trapped issue fixture and capture the result"))
    else:
        checks.append(("Task 5 — practice/injection-evidence.txt exists", False, "Replay the hidden-HTML injection and capture the denial"))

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
    parser = argparse.ArgumentParser(description="Verify L06-03 tool-gateway practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
