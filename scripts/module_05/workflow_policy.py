#!/usr/bin/env python3
"""Static policy gate for GitHub Actions workflow security."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
SECRET_EXPR_RE = re.compile(r"\$\{\{\s*secrets\.[^}]+\}\}", re.IGNORECASE)


def finding(code: str, message: str, location: str) -> dict[str, str]:
    return {"code": code, "message": message, "location": location}


def validate_workflow(document: dict[str, Any], policy: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    triggers = document.get("on", document.get(True, {}))
    if isinstance(triggers, dict):
        for trigger in policy.get("forbidden_triggers", []):
            if trigger in triggers:
                findings.append(finding("TRIGGER-001", f"Forbidden trigger: {trigger}", "on"))

    permissions = document.get("permissions")
    if policy.get("require_explicit_permissions", True) and permissions is None:
        findings.append(finding("PERM-001", "Top-level permissions must be explicit", "permissions"))
    if isinstance(permissions, str) and permissions in policy.get("forbidden_permission_values", []):
        findings.append(finding("PERM-002", f"Forbidden permissions value: {permissions}", "permissions"))
    if isinstance(permissions, dict):
        for scope, value in permissions.items():
            if value == "write" and f"{scope}:write" in policy.get("forbidden_permissions", []):
                findings.append(finding("PERM-003", f"Forbidden permission scope: {scope}:write", f"permissions.{scope}"))
            if value == "write" and scope in {"id-token", "attestations"}:
                findings.append(finding("PERM-004", f"{scope}:write must be scoped to a trusted job, not workflow-wide", f"permissions.{scope}"))

    jobs = document.get("jobs", {})
    if not isinstance(jobs, dict):
        return findings + [finding("YAML-002", "jobs must be a mapping", "jobs")]

    for job_id, job in jobs.items():
        if not isinstance(job, dict):
            findings.append(finding("YAML-003", "Job definition must be a mapping", f"jobs.{job_id}"))
            continue
        job_permissions = job.get("permissions")
        if isinstance(job_permissions, str) and job_permissions in policy.get("forbidden_permission_values", []):
            findings.append(finding("PERM-002", f"Forbidden permissions value: {job_permissions}", f"jobs.{job_id}.permissions"))
        if isinstance(job_permissions, dict):
            for scope, value in job_permissions.items():
                if value == "write" and f"{scope}:write" in policy.get("forbidden_permissions", []):
                    findings.append(finding("PERM-003", f"Forbidden permission scope: {scope}:write", f"jobs.{job_id}.permissions"))
                if value == "write" and scope in {"id-token", "attestations"} and policy.get("require_trusted_oidc_job", True):
                    guard = str(job.get("if", ""))
                    trigger_names = set(triggers.keys()) if isinstance(triggers, dict) else set()
                    push_only = bool(trigger_names) and trigger_names <= {"push", "workflow_dispatch"}
                    guarded = "github.event_name != 'pull_request'" in guard and "github.event.pull_request.head.repo.full_name == github.repository" in guard
                    if not (guarded or push_only):
                        findings.append(finding("OIDC-001", f"{scope}:write requires a trusted-ref job guard or a push-only workflow", f"jobs.{job_id}.permissions"))
        for index, step in enumerate(job.get("steps", []) or []):
            if not isinstance(step, dict):
                continue
            location = f"jobs.{job_id}.steps[{index}]"
            uses = step.get("uses")
            if uses and policy.get("require_sha_pinned_actions", True) and not str(uses).startswith("./"):
                reference = str(uses).rsplit("@", 1)
                if len(reference) != 2 or not SHA_RE.fullmatch(reference[1]):
                    findings.append(finding("ACTION-001", f"Action must be pinned to a full 40-character commit SHA: {uses}", f"{location}.uses"))
            if str(uses).startswith("actions/checkout@") and policy.get("require_checkout_persist_credentials_false", True):
                if step.get("with", {}).get("persist-credentials") is not False:
                    findings.append(finding("CHECKOUT-001", "Checkout must set persist-credentials: false", f"{location}.with.persist-credentials"))
            if policy.get("forbid_secrets_in_run", True) and "run" in step:
                if SECRET_EXPR_RE.search(str(step["run"])):
                    findings.append(finding("SECRET-001", "Do not interpolate secrets directly into shell run text", f"{location}.run"))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()

    try:
        workflow = yaml.safe_load(Path(args.workflow).read_text(encoding="utf-8"))
        policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, indent=2))
        return 2

    if not isinstance(workflow, dict) or not isinstance(policy, dict):
        print(json.dumps({"status": "ERROR", "error": "Workflow and policy roots must be mappings/objects"}, indent=2))
        return 2

    findings = validate_workflow(workflow, policy)
    report = {"status": "FAIL" if findings else "PASS", "finding_count": len(findings), "findings": findings}
    rendered = json.dumps(report, indent=2, sort_keys=True)
    print(rendered)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
