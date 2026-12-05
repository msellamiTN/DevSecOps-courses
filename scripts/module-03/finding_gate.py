#!/usr/bin/env python3
"""Normalize scanner findings and enforce a deterministic, fail-closed training gate."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

KNOWN = {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}

def severity_or_unknown(value: object) -> str:
    text = str(value).upper()
    aliases = {"ERROR": "HIGH", "WARNING": "MEDIUM", "INFORMATIONAL": "INFO", "INFORMATION": "INFO"}
    normalized = aliases.get(text, text)
    return normalized if normalized in KNOWN else "UNKNOWN"

def normalize(source: str, payload: dict) -> list[dict]:
    findings = []
    if source == "semgrep":
        for item in payload.get("results", []):
            extra = item.get("extra") or {}
            findings.append({
                "source": source, "id": item.get("check_id", "unknown"),
                "severity": severity_or_unknown(extra.get("severity")),
                "location": f'{item.get("path", "unknown")}:{(item.get("start") or {}).get("line", 0)}',
                "message": extra.get("message", "Semgrep finding"),
            })
    elif source == "pip-audit":
        for item in payload.get("dependencies", []):
            for vuln in item.get("vulns", []):
                findings.append({
                    "source": source, "id": vuln.get("id", "unknown"),
                    # pip-audit output may not include a normalized severity; fail closed.
                    "severity": severity_or_unknown(vuln.get("severity", "HIGH")),
                    "location": f'{item.get("name", "unknown")}=={item.get("version", "unknown")}',
                    "message": vuln.get("description") or "Dependency advisory",
                })
    elif source == "zap":
        for site in payload.get("site", []):
            for alert in site.get("alerts", []):
                risk_text = str(alert.get("riskdesc") or "").strip()\n                risk = risk_text.split(maxsplit=1)[0] if risk_text else ""
                findings.append({
                    "source": source, "id": str(alert.get("pluginid", alert.get("alert", "unknown"))),
                    "severity": severity_or_unknown(risk),
                    "location": site.get("@name", "unknown"),
                    "message": alert.get("name", "ZAP alert"),
                })
    else:
        raise ValueError(f"Unsupported scanner source: {source}")
    return findings

def evaluate(findings: list[dict]) -> tuple[bool, list[dict]]:
    # Only an explicit LOW, MEDIUM or INFO result is non-blocking.
    blockers = [f for f in findings if f.get("severity") not in {"LOW", "MEDIUM", "INFO"}]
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
    except (OSError, json.JSONDecodeError, ValueError, TypeError, AttributeError) as exc:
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
