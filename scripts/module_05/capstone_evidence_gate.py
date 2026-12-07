#!/usr/bin/env python3
"""Fail-closed validator for the Module 05 SecureBank capstone evidence pack."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

REQUIRED_CONTROLS = (
    "unit", "sast", "sca", "container", "iac", "sbom",
    "signature", "provenance", "promotion", "deployment",
    "admission", "dast", "cleanup",
)
DIGEST_RE = re.compile(r"^sha256:[a-f0-9]{64}$")
REVISION_RE = re.compile(r"^[a-f0-9]{40}$")
ARTIFACT_BOUND_CONTROLS = {
    "sbom", "signature", "provenance", "promotion", "deployment", "admission", "dast"
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_manifest(manifest: dict[str, Any], evidence_root: Path, now: datetime | None = None) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []

    def add(code: str, message: str, location: str) -> None:
        findings.append({"code": code, "message": message, "location": location})

    source = manifest.get("source")
    artifact = manifest.get("artifact")
    if not isinstance(source, dict):
        add("SOURCE-003", "source must be an object", "source")
        source = {}
    if not isinstance(artifact, dict):
        add("ARTIFACT-003", "artifact must be an object", "artifact")
        artifact = {}
    revision = source.get("revision")
    digest = artifact.get("digest")

    if not isinstance(revision, str) or not REVISION_RE.fullmatch(revision):
        add("SOURCE-001", "Source revision must be a full 40-character Git commit SHA", "source.revision")
    if not isinstance(source.get("repository"), str) or not source.get("repository").strip():
        add("SOURCE-002", "Source repository must be a non-empty string", "source.repository")
    if not isinstance(artifact.get("name"), str) or not artifact.get("name").strip():
        add("ARTIFACT-004", "Artifact name must be a non-empty string", "artifact.name")
    if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest):
        add("ARTIFACT-001", "Artifact digest must be sha256:<64 lowercase hex>", "artifact.digest")

    controls = manifest.get("controls")
    if not isinstance(controls, dict):
        return findings + [{"code": "CONTROLS-001", "message": "controls must be an object", "location": "controls"}]

    missing = sorted(set(REQUIRED_CONTROLS) - set(controls))
    for name in missing:
        add("CONTROL-001", f"Required control is missing: {name}", f"controls.{name}")

    root = evidence_root.resolve()
    current = now or datetime.now(timezone.utc)

    for name in REQUIRED_CONTROLS:
        control = controls.get(name)
        if not isinstance(control, dict):
            continue
        status = control.get("status")
        location = f"controls.{name}"
        if status != "PASS":
            if status == "EXCEPTION":
                exception = control.get("exception", {})
                required = ("id", "owner", "approver", "rationale", "expires_at")
                if not isinstance(exception, dict) or any(not exception.get(key) for key in required):
                    add("EXCEPTION-001", "Exception requires id, owner, approver, rationale and expires_at", location + ".exception")
                else:
                    try:
                        expires = datetime.fromisoformat(str(exception["expires_at"]).replace("Z", "+00:00"))
                        if expires.tzinfo is None:
                            raise ValueError("timezone required")
                        if expires.astimezone(timezone.utc) <= current:
                            add("EXCEPTION-002", "Exception is expired", location + ".exception.expires_at")
                    except ValueError:
                        add("EXCEPTION-003", "Exception expiry must be a timezone-aware ISO-8601 timestamp", location + ".exception.expires_at")
            else:
                add("CONTROL-002", f"Control status must be PASS (received {status!r})", location + ".status")

        evidence_file = control.get("evidence_file")
        expected_hash = control.get("evidence_sha256")
        if not isinstance(evidence_file, str) or not evidence_file:
            add("EVIDENCE-001", "Evidence file path is required", location + ".evidence_file")
        elif not isinstance(expected_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_hash):
            add("EVIDENCE-002", "Evidence SHA-256 must be 64 lowercase hex characters", location + ".evidence_sha256")
        else:
            relative = PurePosixPath(evidence_file)
            if "\\" in evidence_file or relative.is_absolute() or ".." in relative.parts:
                add("EVIDENCE-003", "Evidence path must stay inside the evidence root", location + ".evidence_file")
            else:
                candidate = (root / Path(*relative.parts)).resolve()
                if root not in candidate.parents and candidate != root:
                    add("EVIDENCE-003", "Evidence path escapes the evidence root", location + ".evidence_file")
                elif not candidate.is_file():
                    add("EVIDENCE-004", "Evidence file does not exist", location + ".evidence_file")
                elif sha256_file(candidate) != expected_hash:
                    add("EVIDENCE-005", "Evidence file SHA-256 does not match manifest", location + ".evidence_sha256")

        if name in ARTIFACT_BOUND_CONTROLS:
            bound = control.get("artifact_digest")
            if bound != digest:
                add("ARTIFACT-002", "Control must bind to the exact promoted artifact digest", location + ".artifact_digest")

        if name == "signature":
            if control.get("verified") is not True or not control.get("signer_identity") or not control.get("issuer"):
                add("SIGNATURE-001", "Signature evidence requires verified=true, signer_identity and issuer", location)

        if name == "provenance":
            if control.get("source_revision") != revision:
                add("PROVENANCE-001", "Provenance source revision differs from the manifest source revision", location + ".source_revision")
            if control.get("verified") is not True or not control.get("builder_identity") or control.get("source_repository") != source.get("repository"):
                add("PROVENANCE-002", "Provenance must be verified and bind the expected builder and source repository", location)

        if name == "promotion":
            token = control.get("fencing_token")
            if not control.get("promotion_request_uid") or not control.get("idempotency_key") or not isinstance(token, int) or isinstance(token, bool) or token <= 0:
                add("PROMOTION-001", "Promotion evidence requires request UID, idempotency key and positive integer fencing token", location)

        if name == "deployment":
            if not control.get("namespace") or not control.get("deployment_name") or control.get("image_digest") != digest:
                add("DEPLOYMENT-001", "Deployment evidence must identify namespace/deployment and the exact artifact image digest", location)

        if name == "dast":
            if not control.get("target") or control.get("tested_artifact_digest") != digest or control.get("result") != "PASS":
                add("DAST-001", "DAST evidence must identify target, exact tested artifact digest and PASS result", location)

    return findings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--evidence-root", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("manifest root must be a JSON object")
        findings = validate_manifest(manifest, Path(args.evidence_root))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        report = {"status": "ERROR", "error": str(exc), "findings": []}
        rendered = json.dumps(report, indent=2, sort_keys=True)
        print(rendered)
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
        return 2

    report = {"status": "PASS" if not findings else "FAIL", "finding_count": len(findings), "findings": findings}
    rendered = json.dumps(report, indent=2, sort_keys=True)
    print(rendered)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
