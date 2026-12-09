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
import sys

_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(_REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPOSITORY_ROOT))
from datetime import date, datetime, timezone
import re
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
            and isinstance(vulnerability_report.get("Results"), list)
            and len(vulnerability_report["Results"]) > 0,
            "Trivy vulnerability report Results is missing, empty or malformed")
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
                package_identifier = vuln.get("PkgIdentifier")
                product_purl = package_identifier.get("PURL") if isinstance(package_identifier, dict) else None
                findings.append({"kind": "vulnerability", "id": vuln_id,
                                 "severity": normalized, "product_purl": product_purl,
                                 "target": result.get("Target"), "decision": "REJECT"})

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


def apply_vex_decisions(result: dict, bundle: dict, artifact_digest: str,
                        today: date | None = None, vex_policy: dict | None = None) -> dict:
    """Apply narrowly scoped, time-bounded OpenVEX not_affected statements.

    This accepts an OpenVEX-shaped document plus a separate governance approval
    envelope. It is not a full OpenVEX schema validator or cryptographic verifier.
    Only exact vulnerability ID + package PURL + artifact digest matches can
    suppress a vulnerability finding. All other statuses remain blocking.
    """
    require(isinstance(result, dict) and isinstance(result.get("findings"), list),
            "risk result is malformed")
    require(isinstance(bundle, dict), "VEX bundle root must be an object")
    selected_policy = vex_policy or {
        "vex": {
            "accepted_context": "https://openvex.dev/ns/v0.2.0",
            "suppression_status": "not_affected",
            "accepted_justifications": [
                "component_not_present",
                "vulnerable_code_not_present",
                "vulnerable_code_not_in_execute_path",
                "inline_mitigations_already_exist",
            ],
            "require_independent_reviewer": True,
            "require_ticket_reference": True,
            "require_artifact_digest_binding": True,
        }
    }
    require(isinstance(selected_policy, dict) and isinstance(selected_policy.get("vex"), dict),
            "VEX policy must contain a vex object")
    vex_rules = selected_policy["vex"]
    require(vex_rules.get("accepted_context") == "https://openvex.dev/ns/v0.2.0",
            "VEX policy must pin the supported OpenVEX context")
    require(vex_rules.get("suppression_status") == "not_affected",
            "only not_affected VEX status may suppress a finding")
    justifications = vex_rules.get("accepted_justifications")
    require(isinstance(justifications, list) and justifications
            and all(isinstance(item, str) for item in justifications),
            "VEX accepted_justifications must be a non-empty string array")
    require(vex_rules.get("require_independent_reviewer") is True
            and vex_rules.get("require_ticket_reference") is True
            and vex_rules.get("require_artifact_digest_binding") is True,
            "VEX policy cannot disable independent review, ticketing or digest binding")
    require(isinstance(artifact_digest, str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", artifact_digest),
            "artifact digest must be sha256:<64 lowercase hex>")
    require(bundle.get("artifact_digest") == artifact_digest,
            "VEX bundle is not bound to the evaluated artifact digest")
    document = bundle.get("document")
    approvals = bundle.get("approvals")
    require(isinstance(document, dict), "OpenVEX document is missing")
    require(document.get("@context") == vex_rules["accepted_context"],
            "unsupported OpenVEX context")
    require(isinstance(document.get("@id"), str) and document["@id"].strip(),
            "OpenVEX document @id is missing")
    require(isinstance(document.get("author"), str) and document["author"].strip(),
            "OpenVEX author is missing")
    require(isinstance(document.get("version"), str) and document["version"].strip(),
            "OpenVEX version is missing")
    try:
        timestamp = datetime.fromisoformat(document.get("timestamp", "").replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("OpenVEX timestamp must be ISO-8601") from exc
    require(timestamp.tzinfo is not None, "OpenVEX timestamp must include a timezone")
    require(timestamp <= datetime.now(timezone.utc), "OpenVEX timestamp is in the future")
    statements = document.get("statements")
    require(isinstance(statements, list), "OpenVEX statements must be an array")
    require(isinstance(approvals, list), "VEX governance approvals must be an array")

    allowed_justifications = set(justifications)
    statement_index: dict[tuple[str, str], dict] = {}
    for statement in statements:
        require(isinstance(statement, dict), "VEX statement must be an object")
        vulnerability = statement.get("vulnerability")
        products = statement.get("products")
        require(isinstance(vulnerability, dict), "VEX vulnerability must be an object")
        vuln_id = vulnerability.get("name") or vulnerability.get("@id")
        require(isinstance(vuln_id, str) and vuln_id.strip(),
                "VEX vulnerability name or @id is required")
        require(isinstance(products, list) and products,
                f"{vuln_id}: VEX products must be a non-empty array")
        status = statement.get("status")
        require(status in {"not_affected", "affected", "fixed", "under_investigation"},
                f"{vuln_id}: invalid VEX status")
        if status == vex_rules["suppression_status"]:
            require(statement.get("justification") in allowed_justifications,
                    f"{vuln_id}: unsupported or missing not_affected justification")
            require(isinstance(statement.get("impact_statement"), str)
                    and statement["impact_statement"].strip(),
                    f"{vuln_id}: not_affected requires impact_statement")
        for product in products:
            require(isinstance(product, dict), f"{vuln_id}: product entry must be an object")
            purl = product.get("@id")
            require(isinstance(purl, str) and purl.startswith("pkg:"),
                    f"{vuln_id}: product @id must be a package URL")
            key = (vuln_id, purl)
            require(key not in statement_index, f"duplicate VEX statement for {vuln_id} and {purl}")
            statement_index[key] = statement

    approval_index: dict[tuple[str, str], dict] = {}
    current_date = today or date.today()
    required = ("vulnerability_id", "product_purl", "artifact_digest", "expires_on",
                "owner", "reviewer", "ticket_ref", "rationale", "compensating_control")
    for approval in approvals:
        require(isinstance(approval, dict), "VEX approval must be an object")
        require(all(isinstance(approval.get(field), str) and approval[field].strip()
                    for field in required), "VEX approval is missing required governance fields")
        require(approval["artifact_digest"] == artifact_digest,
                "VEX approval artifact digest does not match")
        require(approval["owner"] != approval["reviewer"],
                "VEX owner and independent reviewer must be different")
        require("*" not in approval["vulnerability_id"] and "*" not in approval["product_purl"],
                "wildcard VEX approvals are prohibited")
        try:
            expires = date.fromisoformat(approval["expires_on"])
        except ValueError as exc:
            raise ValueError("VEX approval expires_on must be an ISO date") from exc
        key = (approval["vulnerability_id"], approval["product_purl"])
        require(key not in approval_index, "duplicate VEX governance approval")
        if expires >= current_date:
            approval_index[key] = approval

    remaining: list[dict] = []
    suppressed: list[dict] = []
    for finding in result["findings"]:
        if finding.get("kind") != "vulnerability":
            remaining.append(finding)
            continue
        purl = finding.get("product_purl")
        key = (finding.get("id"), purl)
        statement = statement_index.get(key) if isinstance(purl, str) else None
        approval = approval_index.get(key)
        if statement and statement.get("status") == "not_affected" and approval:
            item = dict(finding)
            item["vex_justification"] = statement["justification"]
            item["vex_document_id"] = document["@id"]
            item["approval_ticket"] = approval["ticket_ref"]
            suppressed.append(item)
        else:
            remaining.append(finding)

    result = dict(result)
    result["findings"] = remaining
    result["vex_suppressed_findings"] = suppressed
    result["decision"] = "REJECT" if remaining else "PASS"
    result["vex_review"] = {
        "artifact_digest": artifact_digest,
        "statements_evaluated": len(statement_index),
        "active_governed_approvals": len(approval_index),
        "suppressed_count": len(suppressed),
        "limitations": [
            "OpenVEX subset only; full official schema and signature validation are not performed.",
            "The governance envelope must be authenticated by an external approval system.",
            "VEX does not change scanner output and must not be interpreted as a vulnerability fix.",
            "Expired, mismatched, unsigned or unreviewed statements do not suppress findings."
        ]
    }
    return result



def apply_authenticated_vex_decision(
    result: dict,
    vex_document_path: Path,
    approval_payload_path: Path,
    signature_bundle_path: Path,
    trust_policy_path: Path,
    artifact_digest: str,
    runner=None,
    now: datetime | None = None,
) -> dict:
    """Suppress only findings covered by a Cosign-verified, exact-scope approval.

    The verifier is invoked inside this function. Callers cannot pass a JSON
    object containing a self-asserted verified=true flag as evidence.
    Human identity, ticket state, role revocation and replay protection remain
    responsibilities of the trusted approval service/registry.
    """
    require(isinstance(result, dict) and isinstance(result.get("findings"), list),
            "risk result is malformed")
    require(isinstance(artifact_digest, str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", artifact_digest),
            "artifact digest must be sha256:<64 lowercase hex>")
    from scripts.module_04_vex_signature_verify import verify_approval

    kwargs = {}
    if runner is not None:
        kwargs["runner"] = runner
    if now is not None:
        kwargs["now"] = now
    verified = verify_approval(
        approval_payload_path, signature_bundle_path, vex_document_path,
        trust_policy_path, artifact_digest, **kwargs
    )
    require(isinstance(verified, dict) and verified.get("verified") is True,
            "VEX approval verifier did not return verified evidence")
    approval = verified.get("approval")
    require(isinstance(approval, dict), "verified VEX approval claims are missing")
    require(approval.get("decision") == "not_affected",
            "only verified not_affected approvals may suppress findings")
    require(approval.get("artifact_digest") == artifact_digest,
            "verified approval is not bound to the evaluated artifact")
    key = (approval.get("vulnerability_id"), approval.get("product_purl"))
    require(all(isinstance(value, str) and value for value in key),
            "verified approval vulnerability/PURL scope is malformed")
    document = load_json(vex_document_path)
    statements = document.get("statements") if isinstance(document, dict) else None
    require(isinstance(statements, list), "OpenVEX statements must be an array")
    matches = []
    for statement in statements:
        if not isinstance(statement, dict):
            continue
        vulnerability = statement.get("vulnerability")
        vuln_id = (vulnerability.get("name") or vulnerability.get("@id")
                   if isinstance(vulnerability, dict) else None)
        products = statement.get("products")
        if vuln_id == key[0] and isinstance(products, list) and any(
            isinstance(product, dict) and product.get("@id") == key[1]
            for product in products
        ):
            matches.append(statement)
    require(len(matches) == 1, "verified approval must match exactly one OpenVEX statement")
    statement = matches[0]
    require(statement.get("status") == "not_affected",
            "verified approval does not reference a not_affected statement")
    require(statement.get("justification") == approval.get("justification"),
            "verified approval justification does not match OpenVEX statement")

    remaining = []
    suppressed = []
    for finding in result["findings"]:
        if (finding.get("kind") == "vulnerability"
                and finding.get("id") == key[0]
                and finding.get("product_purl") == key[1]):
            item = dict(finding)
            item["vex_justification"] = statement["justification"]
            item["vex_document_id"] = document.get("@id")
            item["approval_id"] = approval.get("approval_id")
            item["approval_ticket"] = approval.get("ticket_ref")
            item["approval_signer_identity"] = verified["signature"]["signer_identity"]
            suppressed.append(item)
        else:
            remaining.append(finding)

    updated = dict(result)
    updated["findings"] = remaining
    updated["vex_suppressed_findings"] = suppressed
    updated["decision"] = "REJECT" if remaining else "PASS"
    updated["vex_review"] = {
        "artifact_digest": artifact_digest,
        "approval_id": approval.get("approval_id"),
        "verified_signer_identity": verified["signature"]["signer_identity"],
        "verified_oidc_issuer": verified["signature"]["oidc_issuer"],
        "suppressed_count": len(suppressed),
        "limitations": list(verified.get("limitations", [])) + [
            "Approval ID replay, ticket state and approver-role revocation require a trusted external registry; they are not checked by this local gate.",
            "The signed service assertion is not independent human authentication by this verifier.",
            "VEX disposition does not modify the original scanner result or severity."
        ],
    }
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cyclonedx", required=True, type=Path)
    parser.add_argument("--vulnerabilities", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--vex-bundle", type=Path,
                        help="Legacy unsigned training envelope; rejected by the production CLI")
    parser.add_argument("--vex-policy", type=Path,
                        help="Legacy policy option; not accepted by the production CLI")
    parser.add_argument("--vex-document", type=Path)
    parser.add_argument("--vex-approval-payload", type=Path)
    parser.add_argument("--vex-signature-bundle", type=Path)
    parser.add_argument("--vex-trust-policy", type=Path)
    parser.add_argument("--artifact-digest")
    args = parser.parse_args()
    try:
        result = evaluate(load_json(args.cyclonedx), load_json(args.vulnerabilities),
                          load_json(args.policy))
        if args.vex_bundle or args.vex_policy:
            raise ValueError("unsigned legacy VEX envelopes are compatibility-only and cannot be used by the production CLI")
        secure_inputs = (args.vex_document, args.vex_approval_payload,
                         args.vex_signature_bundle, args.vex_trust_policy, args.artifact_digest)
        if any(secure_inputs) and not all(secure_inputs):
            raise ValueError("--vex-document, --vex-approval-payload, --vex-signature-bundle, --vex-trust-policy and --artifact-digest are required together")
        if all(secure_inputs):
            result = apply_authenticated_vex_decision(
                result, args.vex_document, args.vex_approval_payload,
                args.vex_signature_bundle, args.vex_trust_policy, args.artifact_digest
            )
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
