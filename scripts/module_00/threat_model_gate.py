#!/usr/bin/env python3
"""Validate a STRIDE threat model for completeness and traceable mitigations."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

STRIDE = {"Spoofing", "Tampering", "Repudiation", "Information Disclosure", "Denial of Service", "Elevation of Privilege"}


def validate_model(model: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []

    def add(code: str, message: str, location: str) -> None:
        findings.append({"code": code, "message": message, "location": location})

    if not isinstance(model.get("system_name"), str) or not model["system_name"].strip():
        add("MODEL-001", "system_name is required", "system_name")
    if not isinstance(model.get("scope"), str) or not model["scope"].strip():
        add("MODEL-002", "scope is required", "scope")

    assets = model.get("assets")
    boundaries = model.get("trust_boundaries")
    flows = model.get("data_flows")
    threats = model.get("threats")
    if not isinstance(assets, list) or not assets:
        add("ASSET-001", "At least one asset is required", "assets")
        assets = []
    if not isinstance(boundaries, list) or not boundaries:
        add("BOUNDARY-001", "At least one trust boundary is required", "trust_boundaries")
        boundaries = []
    if not isinstance(flows, list):
        add("FLOW-001", "data_flows must be an array", "data_flows")
        flows = []
    if not isinstance(threats, list) or not threats:
        add("THREAT-001", "At least one threat scenario is required", "threats")
        threats = []

    asset_ids = [x.get("id") for x in assets if isinstance(x, dict)]
    boundary_ids = [x.get("id") for x in boundaries if isinstance(x, dict)]
    if len(asset_ids) != len(set(asset_ids)):
        add("ASSET-002", "Asset identifiers must be unique", "assets")
    if len(boundary_ids) != len(set(boundary_ids)):
        add("BOUNDARY-002", "Trust-boundary identifiers must be unique", "trust_boundaries")

    for index, asset in enumerate(assets):
        if not isinstance(asset, dict) or not asset.get("name") or not asset.get("classification"):
            add("ASSET-003", "Each asset requires name and classification", f"assets[{index}]")

    for index, boundary in enumerate(boundaries):
        if not isinstance(boundary, dict) or not boundary.get("description") or not boundary.get("crossing"):
            add("BOUNDARY-003", "Each boundary requires description and crossing", f"trust_boundaries[{index}]")

    for index, flow in enumerate(flows):
        if not isinstance(flow, dict) or flow.get("source") not in asset_ids or flow.get("destination") not in asset_ids:
            add("FLOW-002", "Each data flow must reference known source and destination assets", f"data_flows[{index}]")
        elif not flow.get("data") or not flow.get("protocol"):
            add("FLOW-003", "Each data flow requires data and protocol", f"data_flows[{index}]")

    threat_ids: list[Any] = []
    for index, threat in enumerate(threats):
        location = f"threats[{index}]"
        if not isinstance(threat, dict):
            add("THREAT-002", "Threat entry must be an object", location)
            continue
        threat_ids.append(threat.get("id"))
        if threat.get("stride") not in STRIDE:
            add("THREAT-003", "Threat must use one of the six STRIDE categories", location + ".stride")
        if not threat.get("scenario") or not threat.get("owner"):
            add("THREAT-004", "Threat requires scenario and accountable owner", location)
        if not threat.get("asset_refs") or any(ref not in asset_ids for ref in threat.get("asset_refs", [])):
            add("THREAT-005", "Threat must reference at least one known asset", location + ".asset_refs")
        if not threat.get("boundary_refs") or any(ref not in boundary_ids for ref in threat.get("boundary_refs", [])):
            add("THREAT-006", "Threat must reference at least one known trust boundary", location + ".boundary_refs")
        mitigations = threat.get("mitigations")
        if not isinstance(mitigations, list) or not mitigations or any(not str(x).strip() for x in mitigations):
            add("THREAT-007", "Threat requires at least one concrete mitigation", location + ".mitigations")
        impact = threat.get("impact")
        likelihood = threat.get("likelihood")
        if not isinstance(impact, int) or isinstance(impact, bool) or not 1 <= impact <= 5:
            add("RISK-001", "impact must be an integer from 1 to 5", location + ".impact")
        if not isinstance(likelihood, int) or isinstance(likelihood, bool) or not 1 <= likelihood <= 5:
            add("RISK-002", "likelihood must be an integer from 1 to 5", location + ".likelihood")
        if isinstance(impact, int) and not isinstance(impact, bool) and isinstance(likelihood, int) and not isinstance(likelihood, bool):
            score = impact * likelihood
            expected = "Low" if score <= 4 else "Medium" if score <= 9 else "High" if score <= 16 else "Critical"
            if threat.get("risk_score") != score:
                add("RISK-003", f"risk_score must equal impact × likelihood ({score})", location + ".risk_score")
            if threat.get("risk_rating") != expected:
                add("RISK-004", f"risk_rating must be {expected} for score {score}", location + ".risk_rating")
        if not threat.get("residual_risk"):
            add("THREAT-008", "Residual risk statement is required", location + ".residual_risk")

    if len(threat_ids) != len(set(threat_ids)):
        add("THREAT-009", "Threat identifiers must be unique", "threats")

    return findings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        model = json.loads(Path(args.model).read_text(encoding="utf-8"))
        if not isinstance(model, dict):
            raise ValueError("threat model root must be a JSON object")
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        report = {"status": "ERROR", "error": str(exc), "findings": []}
        rendered = json.dumps(report, indent=2, sort_keys=True)
        print(rendered)
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
        return 2
    findings = validate_model(model)
    report = {"status": "PASS" if not findings else "FAIL", "finding_count": len(findings), "findings": findings}
    rendered = json.dumps(report, indent=2, sort_keys=True)
    print(rendered)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
