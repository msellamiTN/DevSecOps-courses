#!/usr/bin/env python3
"""Small, fail-closed policy gate for Trivy JSON reports.

Only exact finding keys can be excepted. Exceptions expire and require an owner,
reviewer, rationale and compensating control. Scanner execution errors are handled
by the calling CI step and must never be converted into an empty report.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

BLOCKING_SEVERITIES = {"HIGH", "CRITICAL"}


def finding_key(kind: str, target: str, identifier: str) -> str:
    return f"{kind}:{target}:{identifier}"


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def active_exceptions(document: Any, today: date) -> dict[str, dict[str, str]]:
    if not isinstance(document, dict) or not isinstance(document.get("exceptions"), list):
        raise ValueError("Exception document must contain an exceptions array")

    accepted: dict[str, dict[str, str]] = {}
    for item in document["exceptions"]:
        if not isinstance(item, dict):
            raise ValueError("Each exception must be an object")
        required = ("finding_key", "expires_on", "owner", "reviewer", "rationale", "compensating_control")
        if any(not str(item.get(field, "")).strip() for field in required):
            raise ValueError(f"Exception is missing one of: {', '.join(required)}")
        expiry = date.fromisoformat(item["expires_on"])
        if expiry >= today:
            key = str(item["finding_key"])
            if "*" in key:
                raise ValueError("Wildcard exception keys are prohibited")
            accepted[key] = item
    return accepted


def collect_findings(report: Any) -> list[dict[str, str]]:
    if not isinstance(report, dict) or not isinstance(report.get("Results"), list):
        raise ValueError("Not a valid Trivy JSON report: Results array is missing")

    findings: list[dict[str, str]] = []
    for result in report["Results"]:
        if not isinstance(result, dict):
            continue
        target = str(result.get("Target") or "unknown-target")
        for vuln in result.get("Vulnerabilities") or []:
            severity = str(vuln.get("Severity") or "UNKNOWN").upper()
            if severity in BLOCKING_SEVERITIES:
                identifier = str(vuln.get("VulnerabilityID") or "UNKNOWN-ID")
                findings.append({
                    "kind": "vulnerability",
                    "target": target,
                    "id": identifier,
                    "severity": severity,
                    "key": finding_key("vulnerability", target, identifier),
                })
        for misconfig in result.get("Misconfigurations") or []:
            severity = str(misconfig.get("Severity") or "UNKNOWN").upper()
            if severity in BLOCKING_SEVERITIES:
                identifier = str(misconfig.get("ID") or "UNKNOWN-ID")
                findings.append({
                    "kind": "misconfiguration",
                    "target": target,
                    "id": identifier,
                    "severity": severity,
                    "key": finding_key("misconfiguration", target, identifier),
                })
        for secret in result.get("Secrets") or []:
            identifier = str(secret.get("RuleID") or secret.get("Category") or "UNKNOWN-SECRET")
            findings.append({
                "kind": "secret",
                "target": target,
                "id": identifier,
                "severity": "CRITICAL",
                "key": finding_key("secret", target, identifier),
            })
    return findings


def evaluate(report: Any, exceptions_doc: Any, today: date | None = None) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    current_date = today or date.today()
    exceptions = active_exceptions(exceptions_doc, current_date)
    blocking: list[dict[str, str]] = []
    excepted: list[dict[str, str]] = []
    for finding in collect_findings(report):
        if finding["key"] in exceptions:
            excepted.append(finding)
        else:
            blocking.append(finding)
    return blocking, excepted


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--exceptions", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = load_json(args.report)
        exceptions_doc = load_json(args.exceptions)
        blocking, excepted = evaluate(report, exceptions_doc)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"POLICY ERROR: {exc}", file=sys.stderr)
        return 2

    for item in excepted:
        print(f"EXCEPTED (reviewed, time-bounded): {item['key']}")
    for item in blocking:
        print(f"BLOCK: {item['severity']} {item['key']}")
    if blocking:
        print(f"POLICY FAIL: {len(blocking)} blocking finding(s)")
        return 1
    print(f"POLICY PASS: {len(excepted)} active exception(s), no blocking findings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
