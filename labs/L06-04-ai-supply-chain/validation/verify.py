#!/usr/bin/env python3
"""Local self-practice grader for L06-04 (AI Supply Chain — Signed AI-BOM)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def grade(target_dir: Path) -> int:
    checks: list[tuple[str, bool, str]] = []

    bom = target_dir / "aibom.cdx.json"
    components: list[dict] = []
    if bom.is_file():
        try:
            data = json.loads(bom.read_text(encoding="utf-8"))
            components = data.get("components") or []
            checks.append(("Task 1 — aibom.cdx.json parses as CycloneDX with components", data.get("bomFormat") == "CycloneDX" and len(components) >= 3, "Provide bomFormat=CycloneDX and >=3 components (model, MCP server(s), prompt)"))
        except Exception as exc:  # noqa: BLE001
            checks.append(("Task 1 — aibom.cdx.json parses", False, f"JSON error: {exc}"))
    else:
        checks.append(("Task 1 — practice/aibom.cdx.json exists", False, f"Copy starter/aibom.cdx.json to {bom}"))

    has_model = any(c.get("type") == "machine-learning-model" for c in components)
    checks.append(("Task 2 — AI-BOM lists the ML model powering the agent", has_model, "Add a component with type 'machine-learning-model'"))

    mcp = [c for c in components if c.get("type") == "application" and "mcp" in str(c.get("name", "")).lower()]
    mcp_pinned = bool(mcp) and all(str(c.get("version", "")).startswith("sha256:") for c in mcp)
    checks.append(("Task 3 — every MCP server is inventoried AND pinned by digest", mcp_pinned, "MCP servers get type 'application' + version 'sha256:...' — an unpinned tool server is an uncontrolled dependency"))

    prompt = [c for c in components if "prompt" in str(c.get("name", "")).lower()]
    prompt_hashed = bool(prompt) and any(c.get("hashes") for c in prompt)
    checks.append(("Task 4 — the system prompt is versioned and hash-pinned", prompt_hashed, "Prompt is data: type 'data'/'file', with hashes[{alg:SHA-256,content:...}]"))

    ev = target_dir / "verify-evidence.txt"
    if ev.is_file():
        body = ev.read_text(encoding="utf-8", errors="replace")
        ok = "Verified OK" in body or "verify" in body.lower()
        checks.append(("Task 5 — verify-evidence.txt shows the AI-BOM signed & verified", ok, "Sign the AI-BOM (cosign sign-blob) and capture 'Verified OK' — same flow as L04-02"))
    else:
        checks.append(("Task 5 — practice/verify-evidence.txt exists", False, "Capture the sign+verify output"))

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
    parser = argparse.ArgumentParser(description="Verify L06-04 ai-supply-chain practice artifacts.")
    parser.add_argument("--target", default="practice", help="Target directory")
    args = parser.parse_args()
    target = Path(args.target)
    if not target.is_absolute():
        target = LAB_DIR / target
    return grade(target)


if __name__ == "__main__":
    raise SystemExit(main())
