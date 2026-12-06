#!/usr/bin/env python3
"""Fail-closed release promotion gate backed by the VEX approval registry."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(_REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPOSITORY_ROOT))

from scripts.module_04_vex_approval_registry import ApprovalRegistry


VALID_STATES = {"PASS", "REJECT", "HOLD", "REVOKE"}


def evaluate_promotion(base_evidence_valid: bool | None,
                       required_vex_scopes: list[dict],
                       registry: ApprovalRegistry,
                       now: datetime | None = None) -> dict:
    """Evaluate immutable artifact scope against active, non-revoked approvals.

    None means required base evidence is unavailable (HOLD); False means
    verified base evidence failed (REJECT). Every required VEX scope must have
    exactly one active approval for the same artifact digest, CVE and PURL.
    """
    if base_evidence_valid is None:
        return {"decision": "HOLD", "reason_codes": ["BASE_EVIDENCE_UNAVAILABLE"],
                "approved_scopes": [], "blocked_scopes": required_vex_scopes}
    if base_evidence_valid is not True:
        return {"decision": "REJECT", "reason_codes": ["BASE_EVIDENCE_REJECTED"],
                "approved_scopes": [], "blocked_scopes": required_vex_scopes}
    if not isinstance(required_vex_scopes, list):
        return {"decision": "REJECT", "reason_codes": ["INVALID_REQUIRED_SCOPE"],
                "approved_scopes": [], "blocked_scopes": []}
    approved = []
    blocked = []
    reasons = []
    revoked = False
    for scope in required_vex_scopes:
        if not isinstance(scope, dict) or any(
            not isinstance(scope.get(field), str) or not scope[field].strip()
            for field in ("approval_id", "artifact_digest", "vulnerability_id", "product_purl")
        ):
            blocked.append({"scope": scope, "status": "INVALID"})
            reasons.append("INVALID_REQUIRED_SCOPE")
            continue
        record = registry.lookup(scope["approval_id"], now=now)
        status = record.get("status")
        if status == "REVOKED":
            revoked = True
            blocked.append({"scope": scope, "status": status})
            reasons.append("APPROVAL_REVOKED")
            continue
        if status == "UNKNOWN":
            blocked.append({"scope": scope, "status": status})
            reasons.append("APPROVAL_UNKNOWN")
            continue
        if status == "EXPIRED":
            blocked.append({"scope": scope, "status": status})
            reasons.append("APPROVAL_EXPIRED")
            continue
        if status != "ACTIVE":
            blocked.append({"scope": scope, "status": status})
            reasons.append("APPROVAL_NOT_ACTIVE")
            continue
        exact = all(record.get(field) == scope[field] for field in (
            "approval_id", "artifact_digest", "vulnerability_id", "product_purl"
        ))
        if not exact:
            blocked.append({"scope": scope, "status": "SCOPE_MISMATCH"})
            reasons.append("APPROVAL_SCOPE_MISMATCH")
            continue
        approved.append({"approval_id": scope["approval_id"], "artifact_digest": scope["artifact_digest"],
                         "vulnerability_id": scope["vulnerability_id"], "product_purl": scope["product_purl"]})
    if revoked:
        decision = "REVOKE"
    elif blocked:
        decision = "HOLD" if all(reason in {"APPROVAL_UNKNOWN", "APPROVAL_EXPIRED", "APPROVAL_NOT_ACTIVE"}
                                for reason in reasons) else "REJECT"
    else:
        decision = "PASS"
    return {
        "decision": decision,
        "reason_codes": sorted(set(reasons)) or ["ALL_RELEASE_GATES_SATISFIED"],
        "approved_scopes": approved,
        "blocked_scopes": blocked,
        "evaluated_at": (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--required-scopes", required=True, type=Path)
    parser.add_argument("--base-evidence", choices=("pass", "reject", "unavailable"), required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        scopes = json.loads(args.required_scopes.read_text(encoding="utf-8"))
        base = {"pass": True, "reject": False, "unavailable": None}[args.base_evidence]
        registry = ApprovalRegistry(args.database)
        audit = registry.verify_audit_chain()
        if not audit["valid"]:
            result = {"decision": "HOLD", "reason_codes": ["REGISTRY_AUDIT_CHAIN_INVALID"],
                      "registry_audit": audit}
        else:
            result = evaluate_promotion(base, scopes, registry)
            result["registry_audit"] = audit
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.exit(2, f"ERROR: release promotion: {exc}\n")
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["decision"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
