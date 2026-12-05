#!/usr/bin/env python3
"""Normalize scanner findings and enforce a deterministic training release gate."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

SEVERITY = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}

def normalize(source: str, payload: dict) -> list[dict]:
    findings = []
    if source == "semgrep":
        for item in payload.get("results", []):
            extra = item.get("extra") or {}
            level = str(extra.get("severity", "INFO")).upper()
            findings.append({
                "source": source, "id": item.get("check_id", "unknown"),
                "severity": {"ERROR": "HIGH", "WARNING": "MEDIUM", "INFO": "INFO"}.get(level, level),
                "location": f'{item.get("path", "unknown")}:{(item.get("start") or {}).get("line", 0)}',
                "message": extra.get("message", "Semgrep finding"),
            })
    elif source == "pip-audit":
        for item in payload.get("dependencies", []):
            for vuln in item.get("vulns", []):
                findings.append({
                    "source": source, "id": vuln.get("id", "unknown"),
                    "severity": str(vuln.get("severity") or "HIGH").upper(),
                    "location": f'{item.get("name", "unknown")}=={item.get("version", "unknown")}',
                    "message": vuln.get("description") or "Dependency advisory",
                })
    elif source == "zap":
        for site in payload.get("site", []):
            for alert in site.get("alerts", []):
                risk = str(alert.get("riskdesc", "Informational")).split()[0].upper()
                severity = {"INFORMATIONAL": "INFO", "INFORMATION": "INFO"}.get(risk, risk)
                findings.append({
                    "source": source, "id": alert.get("pluginid", alert.get("alert", "unknown")),
                    "severity": severity,
                    "location": site.get("@name", "unknown"),
                    "message": alert.get("name", "ZAP alert"),
                })
    else:
        raise ValueError(f"Unsupported scanner source: {source}")
    return findings

def evaluate(findings: list[dict]) -> tuple[bool, list[dict]]:
    blockers = [f for f in findings if f["severity"] in {"CRITICAL", "HIGH"}]
    return not blockers, blockers

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["semgrep", "pip-audit", "zap"], required=True)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        payload = json.loads(args.report.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Scanner report root must be an object")
        findings = normalize(args.source, payload)
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"ERROR: invalid scanner report: {exc}")
        return 2
    passed, blockers = evaluate(findings)
    result = {"schema_version": 1, "findings": findings, "blocking_count": len(blockers), "policy": "PASS" if passed else "FAIL"}
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
