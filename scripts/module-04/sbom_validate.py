#!/usr/bin/env python3
"""Fail-closed structural and SHA-256 checks for training SBOM documents.

This is a lightweight sanity validator, not an implementation of the official
CycloneDX or SPDX JSON schemas and not a completeness or authenticity proof.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


def read_object(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: document root must be a JSON object")
    return payload


def validate_cyclonedx(path: Path) -> int:
    doc = read_object(path)
    if doc.get("bomFormat") != "CycloneDX":
        raise ValueError("CycloneDX bomFormat must equal 'CycloneDX'")
    if not isinstance(doc.get("specVersion"), str) or not doc["specVersion"]:
        raise ValueError("CycloneDX specVersion is missing")
    if not isinstance(doc.get("serialNumber"), str) or not doc["serialNumber"]:
        raise ValueError("CycloneDX serialNumber is missing")
    components = doc.get("components")
    if not isinstance(components, list) or not components:
        raise ValueError("CycloneDX components inventory is empty or malformed")
    for index, component in enumerate(components):
        if not isinstance(component, dict) or not component.get("name"):
            raise ValueError(f"CycloneDX component {index} has no name")
    return len(components)


def validate_spdx(path: Path) -> int:
    doc = read_object(path)
    if not str(doc.get("spdxVersion", "")).startswith("SPDX-2."):
        raise ValueError("SPDX version must use the SPDX-2.x family")
    for field in ("SPDXID", "name", "dataLicense", "documentNamespace"):
        if not isinstance(doc.get(field), str) or not doc[field]:
            raise ValueError(f"SPDX document field {field} is missing")
    packages = doc.get("packages")
    if not isinstance(packages, list) or not packages:
        raise ValueError("SPDX package inventory is empty or malformed")
    for index, package in enumerate(packages):
        if not isinstance(package, dict) or not package.get("name"):
            raise ValueError(f"SPDX package {index} has no name")
    return len(packages)


def validate_hashes(
    manifest: Path, base: Path, required_files: list[Path] | None = None
) -> int:
    """Verify all sidecar entries; optionally require exact artifact/report paths.

    The optional argument preserves the import-level API used by existing tests
    and callers while the CLI supplies the required SBOM and archive paths.
    """
    required_files = required_files or []
    base = base.resolve()
    entries: dict[Path, str] = {}
    for line_number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64})  (.+)", line)
        if not match:
            raise ValueError(f"{manifest}:{line_number}: malformed sha256sum entry")
        expected, relative = match.groups()
        target = (base / relative).resolve()
        if base not in target.parents:
            raise ValueError(f"{manifest}:{line_number}: path escapes report directory")
        if target in entries:
            raise ValueError(f"{manifest}:{line_number}: duplicate manifest entry: {relative}")
        if not target.is_file():
            raise ValueError(f"{manifest}:{line_number}: file not found: {relative}")
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual.lower() != expected.lower():
            raise ValueError(f"{manifest}:{line_number}: SHA-256 mismatch: {relative}")
        entries[target] = relative

    if not entries:
        raise ValueError("hash manifest is empty")
    for required in required_files:
        resolved = required.resolve()
        if resolved not in entries:
            raise ValueError(f"hash manifest does not contain required file: {required}")
    return len(entries)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Lightweight SBOM structure and sidecar consistency checks."
    )
    parser.add_argument("--cyclonedx", required=True, type=Path)
    parser.add_argument("--spdx", required=True, type=Path)
    parser.add_argument("--hashes", required=True, type=Path)
    parser.add_argument(
        "--artifact",
        type=Path,
        help="Optional immutable input archive; require its hash in the same manifest.",
    )
    args = parser.parse_args()
    try:
        cdx_count = validate_cyclonedx(args.cyclonedx)
        spdx_count = validate_spdx(args.spdx)
        required = [args.cyclonedx, args.spdx]
        if args.artifact:
            required.append(args.artifact)
        hash_count = validate_hashes(args.hashes, args.hashes.parent, required)
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        parser.exit(2, f"FAIL: SBOM validation: {exc}\n")
    print(
        f"PASS: CycloneDX components={cdx_count}; SPDX packages={spdx_count}; "
        f"verified SHA-256 entries={hash_count}"
    )
    print(
        "NOTE: these checks prove document structure and sidecar consistency only. "
        "They do not prove official schema conformance, inventory completeness, "
        "artifact-to-SBOM provenance or authenticity."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
