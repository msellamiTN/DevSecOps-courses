#!/usr/bin/env python3
"""Assert that vulnerable scanner fixtures fail and fixed fixtures pass the common gate."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from finding_gate import evaluate, normalize


def load_report(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Report root must be an object: {path}")
    return payload


def write_result(path: Path, source: str, findings: list[dict], passed: bool, blockers: list[dict]) -> None:
    result = {
        "schema_version": 1,
        "source": source,
        "findings": findings,
        "blocking_count": len(blockers),
        "policy": "PASS" if passed else "FAIL",
    }
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["semgrep", "pip-audit"], required=True)
    parser.add_argument("--positive", required=True, type=Path)
    parser.add_argument("--negative", required=True, type=Path)
    parser.add_argument("--positive-output", required=True, type=Path)
    parser.add_argument("--negative-output", required=True, type=Path)
    args = parser.parse_args()

    try:
        positive = normalize(args.source, load_report(args.positive))
        negative = normalize(args.source, load_report(args.negative))
        positive_passed, positive_blockers = evaluate(positive)
        negative_passed, negative_blockers = evaluate(negative)
        if not positive:
            raise ValueError("Positive fixture produced no normalized findings.")
        if positive_passed or not positive_blockers:
            raise ValueError("Common policy gate did not block the vulnerable positive fixture.")
        if negative:
            raise ValueError("Fixed negative fixture unexpectedly produced normalized findings.")
        if not negative_passed or negative_blockers:
            raise ValueError("Common policy gate did not accept the fixed negative fixture.")
        write_result(args.positive_output, args.source, positive, positive_passed, positive_blockers)
        write_result(args.negative_output, args.source, negative, negative_passed, negative_blockers)
    except (OSError, json.JSONDecodeError, ValueError, TypeError, AttributeError) as exc:
        parser.exit(2, f"ERROR: fixture gate validation failed: {exc}\n")

    print(
        f"PASS: {args.source} positive findings={len(positive)} "
        f"(blocked); negative findings={len(negative)} (accepted)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
