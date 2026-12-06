#!/usr/bin/env python3
"""Verify a signed VEX approval assertion and its exact scope.

This tool verifies a Cosign signed-blob bundle over the exact approval payload
bytes, constrains the signer identity and OIDC issuer, then validates payload
claims against the VEX document and artifact under evaluation.

It does not independently authenticate a human. The configured signer must be
a trusted approval service that authenticates the human approver, checks role
authorization and separation of duties, and issues this signed assertion.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HEX_256 = re.compile(r"^[0-9a-f]{64}$")
ARTIFACT_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
ALLOWED_JUSTIFICATIONS = {
    "component_not_present",
    "vulnerable_code_not_present",
    "vulnerable_code_not_in_execute_path",
    "inline_mitigations_already_exist",
}
REQUIRED_FIELDS = {
    "schema_version", "approval_id", "vex_document_sha256",
    "vulnerability_id", "product_purl", "artifact_digest", "decision",
    "justification", "impact_statement_sha256", "requester_subject",
    "approver_subject", "approver_role", "issued_at", "not_before",
    "expires_at", "ticket_ref", "rationale", "compensating_control",
    "policy_version",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def parse_timestamp(value: Any, field: str) -> datetime:
    require(isinstance(value, str) and value.strip(), f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    require(parsed.tzinfo is not None, f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"),
                          object_pairs_hook=_reject_duplicate_keys)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot load JSON from {path}: {exc}") from exc


def validate_payload(payload: Any, policy: dict, vex_document: dict,
                     expected_artifact_digest: str, now: datetime | None = None) -> dict:
    require(isinstance(payload, dict), "approval payload must be a JSON object")
    require(set(payload) == REQUIRED_FIELDS,
            "approval payload fields do not match the strict v1 contract")
    require(isinstance(policy.get("accepted_justifications"), list)
            and isinstance(policy.get("allowed_approver_roles"), list),
            "trust policy role and justification allowlists must be arrays")
    require(payload.get("schema_version") == "data2ai.vex-approval/v1",
            "unsupported approval schema_version")
    require(payload.get("decision") == "not_affected",
            "only not_affected approval assertions are admissible")
    require(payload.get("justification") in ALLOWED_JUSTIFICATIONS,
            "approval justification is not allowed")
    require(payload.get("justification") in policy["accepted_justifications"],
            "approval justification is not allowed by trust policy")
    require(isinstance(payload.get("approval_id"), str)
            and re.fullmatch(r"[A-Za-z0-9._:-]{16,128}", payload["approval_id"]),
            "approval_id is malformed")
    require(isinstance(payload.get("vulnerability_id"), str)
            and payload["vulnerability_id"].strip()
            and "*" not in payload["vulnerability_id"],
            "wildcard or empty vulnerability scope is prohibited")
    require(isinstance(payload.get("product_purl"), str)
            and payload["product_purl"].startswith("pkg:")
            and "*" not in payload["product_purl"],
            "wildcard or invalid PURL scope is prohibited")
    require(isinstance(payload.get("artifact_digest"), str)
            and ARTIFACT_DIGEST.fullmatch(payload["artifact_digest"]),
            "artifact_digest must be sha256:<64 lowercase hex>")
    require(payload["artifact_digest"] == expected_artifact_digest,
            "approval artifact digest does not match evaluated artifact")
    require(HEX_256.fullmatch(str(payload.get("vex_document_sha256", ""))) is not None,
            "vex_document_sha256 must be a lowercase SHA-256 digest")
    require(HEX_256.fullmatch(str(payload.get("impact_statement_sha256", ""))) is not None,
            "impact_statement_sha256 must be a lowercase SHA-256 digest")
    require(payload["vex_document_sha256"] == hashlib.sha256(
        json.dumps(vex_document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest(), "VEX document digest does not match canonical JSON payload")
    require(isinstance(vex_document, dict)
            and vex_document.get("@context") == "https://openvex.dev/ns/v0.2.0",
            "unsupported or missing OpenVEX context")
    matched = []
    for statement in vex_document.get("statements", []):
        vulnerability = statement.get("vulnerability", {}) if isinstance(statement, dict) else {}
        vuln_id = vulnerability.get("name") or vulnerability.get("@id")
        products = statement.get("products", []) if isinstance(statement, dict) else []
        if vuln_id == payload["vulnerability_id"] and any(
            isinstance(product, dict) and product.get("@id") == payload["product_purl"]
            for product in products
        ):
            matched.append(statement)
    require(len(matched) == 1, "approval must match exactly one VEX vulnerability/PURL statement")
    statement = matched[0]
    require(statement.get("status") == "not_affected",
            "VEX statement status is not not_affected")
    require(statement.get("justification") == payload["justification"],
            "approval justification does not match VEX statement")
    impact = statement.get("impact_statement")
    require(isinstance(impact, str) and impact.strip(),
            "VEX impact_statement is missing")
    require(hashlib.sha256(impact.encode("utf-8")).hexdigest() == payload["impact_statement_sha256"],
            "impact_statement digest does not match")
    for field in ("requester_subject", "approver_subject", "approver_role",
                  "ticket_ref", "rationale", "compensating_control", "policy_version"):
        require(isinstance(payload.get(field), str) and payload[field].strip(),
                f"{field} must be a non-empty string")
    require(payload["requester_subject"] != payload["approver_subject"],
            "requester and authenticated approver must be different")
    require(payload["approver_role"] in policy["allowed_approver_roles"],
            "approver role is not authorized by trust policy")
    current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    issued = parse_timestamp(payload["issued_at"], "issued_at")
    not_before = parse_timestamp(payload["not_before"], "not_before")
    expires = parse_timestamp(payload["expires_at"], "expires_at")
    require(issued <= current, "approval was issued in the future")
    require(issued <= not_before, "not_before must not precede issued_at")
    require(not_before <= current, "approval is not yet valid")
    require(expires > current, "approval has expired")
    require(expires > not_before, "expires_at must be after not_before")
    lifetime = (expires - issued).total_seconds()
    maximum = policy.get("maximum_approval_lifetime_seconds")
    require(isinstance(maximum, int) and maximum > 0,
            "maximum_approval_lifetime_seconds must be a positive integer")
    require(lifetime <= maximum, "approval lifetime exceeds trust policy maximum")
    return {
        "approval_id": payload["approval_id"],
        "artifact_digest": payload["artifact_digest"],
        "vulnerability_id": payload["vulnerability_id"],
        "product_purl": payload["product_purl"],
        "decision": payload["decision"],
        "justification": payload["justification"],
        "ticket_ref": payload["ticket_ref"],
        "vex_document_sha256": payload["vex_document_sha256"],
        "impact_statement_sha256": payload["impact_statement_sha256"],
        "approver_subject": payload["approver_subject"],
        "approver_role": payload["approver_role"],
        "issued_at": issued.isoformat(),
        "expires_at": expires.isoformat(),
        "policy_version": payload["policy_version"],
    }


def verify_cosign(payload_path: Path, bundle_path: Path, policy: dict,
                  runner=subprocess.run) -> dict:
    require(payload_path.is_file() and payload_path.stat().st_size > 0,
            "signed approval payload is missing or empty")
    require(bundle_path.is_file() and bundle_path.stat().st_size > 0,
            "Cosign signature bundle is missing or empty")
    identity = policy.get("expected_signer_identity")
    issuer = policy.get("expected_oidc_issuer")
    binary = policy.get("cosign_binary", "cosign")
    require(isinstance(identity, str) and identity.startswith("https://"),
            "trust policy must define an exact HTTPS signer identity")
    require(isinstance(issuer, str) and issuer.startswith("https://"),
            "trust policy must define an exact HTTPS OIDC issuer")
    require(isinstance(binary, str) and binary.strip(), "Cosign binary is not configured")
    command = [
        binary, "verify-blob", str(payload_path),
        "--bundle", str(bundle_path),
        "--certificate-identity", identity,
        "--certificate-oidc-issuer", issuer,
    ]
    try:
        completed = runner(command, check=False, capture_output=True, text=True)
    except OSError as exc:
        raise ValueError(f"cannot execute Cosign verifier: {exc}") from exc
    require(completed.returncode == 0,
            "Cosign signature verification failed for the configured signer identity and issuer")
    return {
        "verified": True,
        "signer_identity": identity,
        "oidc_issuer": issuer,
        "verifier": binary,
        "verification": "cosign verify-blob",
        "payload_sha256": sha256_file(payload_path),
        "bundle_sha256": sha256_file(bundle_path),
    }


def verify_approval(payload_path: Path, bundle_path: Path, vex_path: Path,
                    policy_path: Path, expected_artifact_digest: str,
                    runner=subprocess.run, now: datetime | None = None) -> dict:
    trust_root = load_json(policy_path)
    trust = trust_root.get("vex_trust") if isinstance(trust_root, dict) else None
    require(isinstance(trust, dict), "trust policy must contain vex_trust object")
    payload = load_json(payload_path)
    vex_document = load_json(vex_path)
    # Signature is verified before any claims in the signed payload are trusted.
    signature = verify_cosign(payload_path, bundle_path, trust, runner=runner)
    claims = validate_payload(payload, trust, vex_document, expected_artifact_digest, now=now)
    return {
        "verified": True,
        "signature": signature,
        "approval": claims,
        "limitations": [
            "Human approver identity is asserted by the trusted approval service; this tool does not authenticate humans.",
            "Ticket status, role revocation and approval-ID replay require an authenticated external registry integration.",
            "Transparency inclusion is delegated to the pinned Cosign verifier and supplied bundle."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", required=True, type=Path)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--vex-document", required=True, type=Path)
    parser.add_argument("--trust-policy", required=True, type=Path)
    parser.add_argument("--artifact-digest", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = verify_approval(args.payload, args.bundle, args.vex_document,
                                 args.trust_policy, args.artifact_digest)
    except (ValueError, TypeError) as exc:
        parser.exit(2, f"ERROR: VEX approval verification: {exc}\n")
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
