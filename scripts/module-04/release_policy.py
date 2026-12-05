#!/usr/bin/env python3
"""Fail-closed release evidence policy evaluator.

This evaluates a machine-readable evidence bundle produced by trusted verifier
steps. It does NOT perform cryptographic signature or attestation verification.
The caller must populate verification fields only from successful, identity-
constrained Cosign and provenance verifier executions.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def evaluate(bundle: dict, policy: dict) -> list[str]:
    require(isinstance(bundle, dict), "evidence bundle root must be an object")
    require(isinstance(policy, dict), "policy root must be an object")

    artifact = bundle.get("artifact")
    source = bundle.get("source")
    sboms = bundle.get("sboms")
    signature = bundle.get("signature")
    provenance = bundle.get("provenance")
    expected = policy.get("expected")

    for name, value in (
        ("artifact", artifact), ("source", source), ("sboms", sboms),
        ("signature", signature), ("provenance", provenance),
        ("expected", expected),
    ):
        require(isinstance(value, dict), f"{name} evidence is missing or malformed")

    digest = artifact.get("digest")
    require(isinstance(digest, str) and DIGEST.fullmatch(digest), "artifact digest must be sha256:<64 lowercase hex>")
    require(digest == expected.get("artifact_digest"), "artifact digest does not match release policy")

    repository = source.get("repository")
    revision = source.get("revision")
    require(nonempty(repository), "source repository is missing")
    require(nonempty(revision), "source revision is missing")
    require(repository == expected.get("source_repository"), "source repository is not approved")
    require(revision == expected.get("source_revision"), "source revision does not match release policy")

    for field in ("cyclonedx_sha256", "spdx_sha256"):
        value = sboms.get(field)
        require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), f"{field} is missing or malformed")
    require(sboms.get("subject_digest") == digest, "SBOM subject digest does not match artifact")

    require(signature.get("verified") is True, "signature verification did not pass")
    require(signature.get("subject_digest") == digest, "signature subject digest does not match artifact")
    require(signature.get("signer_identity") == expected.get("signer_identity"), "signer identity is not approved")
    require(signature.get("issuer") == expected.get("issuer"), "signature issuer is not approved")
    require(nonempty(signature.get("verifier")) and nonempty(signature.get("verifier_version")), "signature verifier provenance is missing")

    require(provenance.get("verified") is True, "provenance attestation verification did not pass")
    require(provenance.get("subject_digest") == digest, "provenance subject digest does not match artifact")
    require(provenance.get("source_repository") == repository, "provenance source repository does not match source evidence")
    require(provenance.get("source_revision") == revision, "provenance source revision does not match source evidence")
    require(provenance.get("builder_identity") == expected.get("builder_identity"), "builder identity is not approved")
    require(provenance.get("issuer") == expected.get("issuer"), "provenance issuer is not approved")
    require(nonempty(provenance.get("verifier")) and nonempty(provenance.get("verifier_version")), "provenance verifier provenance is missing")

    return [
        "artifact digest matches the release policy",
        "source repository and revision are approved",
        "CycloneDX and SPDX evidence hashes are present and bound to the artifact",
        "signature verification result and signer identity satisfy policy",
        "provenance verification result, subject, source and builder satisfy policy",
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    args = parser.parse_args()
    try:
        bundle = json.loads(args.evidence.read_text(encoding="utf-8"))
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        checks = evaluate(bundle, policy)
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        parser.exit(1, f"REJECT: release evidence policy: {exc}\n")
    print("PROMOTION POLICY: PASS")
    for check in checks:
        print(f"- {check}")
    print("TRUST NOTE: this gate consumes verifier results; it does not itself perform cryptographic verification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
