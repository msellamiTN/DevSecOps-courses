#!/usr/bin/env python3
"""Extract and validate GitHub artifact-attestation provenance after gh verification.

This parser is not a signature verifier. It must only consume JSON emitted by a
successful `gh attestation verify` invocation constrained to the expected
repository, signer workflow and source ref.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any


def walk(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def statements(report: Any) -> list[dict]:
    found = []
    for node in walk(report):
        statement = node.get("statement")
        if isinstance(statement, dict) and isinstance(statement.get("subject"), list):
            found.append(statement)
    # Some CLI versions expose statement directly.
    if isinstance(report, dict) and isinstance(report.get("statement"), dict):
        found.append(report["statement"])
    unique = []
    seen = set()
    for item in found:
        marker = id(item)
        if marker not in seen:
            unique.append(item)
            seen.add(marker)
    return unique


def extract(report: Any, artifact: Path, repository: str, revision: str, ref: str, workflow_path: str, server_url: str = "https://github.com", caller_workflow_path: str | None = None) -> dict:
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    candidates = statements(report)
    if not candidates:
        raise ValueError("gh attestation JSON contains no verified in-toto statement")

    matched = []
    for statement in candidates:
        subjects = statement.get("subject", [])
        subject_match = any(
            isinstance(subject, dict)
            and isinstance(subject.get("digest"), dict)
            and subject["digest"].get("sha256") == digest
            for subject in subjects
        )
        if not subject_match:
            continue

        predicate_type = statement.get("predicateType")
        if predicate_type != "https://slsa.dev/provenance/v1":
            continue

        predicate = statement.get("predicate")
        if not isinstance(predicate, dict):
            continue
        build_definition = predicate.get("buildDefinition")
        run_details = predicate.get("runDetails")
        if not isinstance(build_definition, dict) or not isinstance(run_details, dict):
            continue
        if build_definition.get("buildType") != "https://actions.github.io/buildtypes/workflow/v1":
            continue

        dependencies = build_definition.get("resolvedDependencies", [])
        source_match = False
        expected_source_prefix = f"git+{server_url}/{repository}@"
        for dependency in dependencies if isinstance(dependencies, list) else []:
            if not isinstance(dependency, dict):
                continue
            uri = str(dependency.get("uri", ""))
            digest_data = dependency.get("digest", {})
            if (
                uri.startswith(expected_source_prefix)
                and isinstance(digest_data, dict)
                and digest_data.get("gitCommit") == revision
            ):
                source_match = True
                break

        external = build_definition.get("externalParameters", {})
        workflow = external.get("workflow", {}) if isinstance(external, dict) else {}
        workflow_repo = str(workflow.get("repository", "")) if isinstance(workflow, dict) else ""
        workflow_ref = str(workflow.get("ref", "")) if isinstance(workflow, dict) else ""
        workflow_file = str(workflow.get("path", "")) if isinstance(workflow, dict) else ""
        builder = run_details.get("builder", {})
        builder_id = str(builder.get("id", "")) if isinstance(builder, dict) else ""
        expected_builder = f"{server_url}/{repository}/{workflow_path}@{ref}"

        if not source_match:
            continue
        accepted_workflow_files = {workflow_path}
        if caller_workflow_path:
            accepted_workflow_files.add(caller_workflow_path)
        if workflow_repo != f"{server_url}/{repository}" or workflow_ref != ref or workflow_file not in accepted_workflow_files:
            continue
        if builder_id != expected_builder:
            continue

        matched.append((statement, builder_id))

    if len(matched) != 1:
        raise ValueError(
            "expected exactly one GitHub workflow SLSA v1 statement matching artifact digest, "
            "source repository/commit, workflow identity and runDetails.builder.id; "
            f"matched={len(matched)}"
        )

    _, builder_identity = matched[0]
    return {
        "verified": True,
        "subject_digest": f"sha256:{digest}",
        "source_repository": repository,
        "source_revision": revision,
        "builder_identity": builder_identity,
        "caller_workflow_path": caller_workflow_path or workflow_path,
        "issuer": "https://token.actions.githubusercontent.com",
        "verifier": "gh attestation verify",
        "verifier_version": "see gh --version in CI evidence",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--workflow-path", required=True, help="Reusable workflow path that is the attestation builder.")
    parser.add_argument("--caller-workflow-path", help="Top-level workflow path recorded in SLSA externalParameters; defaults to --workflow-path.")
    parser.add_argument("--server-url", default="https://github.com")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        evidence = extract(
            report, args.artifact, args.repository, args.revision, args.ref,
            args.workflow_path, args.server_url, args.caller_workflow_path
        )
        args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        parser.exit(1, f"REJECT: attestation evidence: {exc}\n")
    print(f"PASS: verified provenance subject={evidence['subject_digest']} source={evidence['source_repository']}@{evidence['source_revision']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
