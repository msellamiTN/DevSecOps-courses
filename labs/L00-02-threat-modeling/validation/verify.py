#!/usr/bin/env python3
"""Local self-practice grader for L00-02 (Threat Modeling)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_DIR.parent.parent
GATE_SCRIPT = REPO_ROOT / "scripts" / "module-00" / "threat_model_gate.py"


def resolve_model_file(target: Path) -> Path | None:
    if target.is_file():
        return target
    candidate = target / "threat-model.json"
    if candidate.is_file():
        return candidate
    return None


def grade(target: Path) -> int:
    model_file = resolve_model_file(target)
    checks: list[tuple[str, bool, str]] = []

    if model_file is None:
        checks.append(("Task 1 — practice/threat-model.json exists", False, f"Copy starter/threat-model.template.json to {target / 'threat-model.json'}"))
    else:
        checks.append(("Task 1 — threat-model.json exists", True, ""))
        try:
            data = json.loads(model_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            checks.append(("Task 2 — valid JSON syntax", False, f"Fix JSON syntax error: {exc}"))
            data = None

        if isinstance(data, dict):
            assets = data.get("assets") or []
            boundaries = data.get("trust_boundaries") or []
            threats = data.get("threats") or []
            checks.append(("Task 2 — at least 2 assets and 2 trust boundaries defined", len(assets) >= 2 and len(boundaries) >= 2, "Define >= 2 assets and >= 2 trust_boundaries"))
            stride_cats = {t.get("stride") for t in threats if isinstance(t, dict) and t.get("stride")}
            checks.append(("Task 3 — at least 2 distinct STRIDE threat categories covered", len(stride_cats) >= 2, "Add threats covering at least 2 distinct STRIDE categories"))

            proc = subprocess.run(
                [sys.executable, str(GATE_SCRIPT), "--model", str(model_file)],
                capture_output=True,
                text=True,
            )
            checks.append(("Task 4 — threat_model_gate.py passes", proc.returncode == 0, (proc.stderr or proc.stdout).strip()[:200]))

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
    parser = argparse.ArgumentParser(description="Verify L00-02 practice threat model.")
    parser.add_argument("--target", default="practice", help="Target directory or JSON file path")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
