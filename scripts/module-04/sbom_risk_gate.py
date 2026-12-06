#!/usr/bin/env python3
"""Fail-closed SBOM risk gate for CycloneDX inventory and Trivy vulnerability JSON.

This is a training policy evaluator, not a vulnerability scanner, license lawyer,
or substitute for vendor VEX review. It consumes scanner output and an explicit
organization policy; it never infers that an absent finding means an artifact is safe.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

BLOCKING = {"CRITICAL", "HIGH"}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc


def component_licenses(component: dict) -> list[str]:
    values: list[str] = []
    for entry in component.get("licenses") or []:
        if not isinstance(entry, dict):
            continue
        license_obj = entry.get("license")
        if isinstance(license_obj, dict):
            identifier = license_obj.get("id") or license_obj.get("name")
            if isinstance(identifier, str) and identifier.strip():
                values.append(identifier.strip())
        expression = entry.get("expression")
        if isinstance(expression, str) and expression.strip():
            values.append(expression.strip())
    return values


def evaluate(cyclonedx: dict, vulnerability_report: dict, policy: dict) -> dict:
    require(isinstance(cyclonedx, dict) and cyclonedx.get("bomFormat") == "CycloneDX",
            "input must be a CycloneDX document")
    components = cyclonedx.get("components")
    require(isinstance(components, list) and components,
            "CycloneDX component inventory is missing or empty")
    require(isinstance(vulnerability_report, dict)
            and isinstance(vulnerability_report.get("Results"), list),
            "Trivy vulnerability report Results is missing or malformed")
    require(isinstance(policy, dict), "policy root must be an object")

    blocked_severities = policy.get("blocked_severities")
    denied_licenses = policy.get("denied_licenses")
    unknown_license_action = policy.get("unknown_license_action")
    require(isinstance(blocked_severities, list)
            and all(isinstance(x, str) for x in blocked_severities),
            "blocked_severities must be a list of strings")
    require(isinstance(denied_licenses, list)
            and all(isinstance(x, str) for x in denied_licenses),
            "denied_licenses must be a list of strings")
    require(unknown_license_action in {"reject", "warn", "allow"},
            "unknown_license_action must be reject, warn or allow")

    findings: list[dict] = []
    for result in vulnerability_report["Results"]:
        require(isinstance(result, dict), "Trivy result entry must be an object")
        for vuln in result.get("Vulnerabilities") or []:
            require(isinstance(vuln, dict), "Trivy vulnerability entry must be an object")
            vuln_id = vuln.get("VulnerabilityID")
            severity = vuln.get("Severity")
            require(isinstance(vuln_id, str) and vuln_id.strip(),
                    "vulnerability without an identifier is not admissible")
            require(isinstance(severity, str) and severity.upper() in
                    {"UNKNOWN", "LOW", "MEDIUM", "HIGH", "CRITICAL"},
                    f"{vuln_id}: missing or unrecognized severity")
            normalized = severity.upper()
            if normalized == "UNKNOWN" or normalized in {x.upper() for x in blocked_severities}:
                findings.append({"kind": "vulnerability", "id": vuln_id,
                                 "severity": normalized, "decision": "REJECT"})

    denied = {item.casefold() for item in denied_licenses}
    unknown_components: list[str] = []
    for component in components:
        require(isinstance(component, dict), "CycloneDX component entry must be an object")
        name = component.get("name")
        version = component.get("version", "")
        label = f"{name or '<unnamed>'}@{version}"
        licenses = component_licenses(component)
        if not licenses:
            unknown_components.append(label)
            if unknown_license_action == "reject":
                findings.append({"kind": "license", "id": label,
                                 "severity": "UNKNOWN", "decision": "REJECT"})
            continue
        for license_id in licenses:
            if license_id.casefold() in denied:
                findings.append({"kind": "license", "id": license_id,
                                 "component": label, "decision": "REJECT"})

    rejected = bool(findings)
    return {
        "decision": "REJECT" if rejected else "PASS",
        "component_count": len(components),
        "unknown_license_components": unknown_components,
        "findings": findings,
        "limitations": [
            "SBOM completeness and scanner coverage are not proven by this gate.",
            "License identifiers and expressions require legal/compliance interpretation.",
            "VEX, exploitability, reachability and exception governance are outside this baseline."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cyclonedx", required=True, type=Path)
    parser.add_argument("--vulnerabilities", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = evaluate(load_json(args.cyclonedx), load_json(args.vulnerabilities),
                          load_json(args.policy))
    except (ValueError, TypeError) as exc:
        parser.exit(2, f"ERROR: SBOM risk gate: {exc}\n")
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    if result["decision"] == "REJECT":
        print("SBOM RISK POLICY: REJECT")
        return 1
    print("SBOM RISK POLICY: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
