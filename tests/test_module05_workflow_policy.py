from __future__ import annotations

import json
import unittest
from pathlib import Path

import yaml

from scripts.module_05.workflow_policy import validate_workflow

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "labs/L05-01-secure-pipeline/policy/workflow-security-policy.json").read_text())


class WorkflowPolicyTests(unittest.TestCase):
    def load_fixture(self, name: str):
        return yaml.safe_load((ROOT / f"labs/L05-01-secure-pipeline/fixtures/{name}").read_text())

    def test_secure_fixture_passes(self):
        self.assertEqual([], validate_workflow(self.load_fixture("secure-pipeline.yml"), POLICY))

    def test_insecure_fixture_fails_with_expected_categories(self):
        findings = validate_workflow(
            yaml.safe_load((ROOT / "labs/L05-01-secure-pipeline/starter/insecure-pipeline.yml").read_text()),
            POLICY,
        )
        codes = {item["code"] for item in findings}
        self.assertTrue({"TRIGGER-001", "PERM-002", "ACTION-001", "CHECKOUT-001", "SECRET-001"} <= codes)

    def test_mutable_action_tag_is_rejected(self):
        doc = self.load_fixture("secure-pipeline.yml")
        doc["jobs"]["validate"]["steps"][0]["uses"] = "actions/checkout@v4"
        self.assertIn("ACTION-001", {x["code"] for x in validate_workflow(doc, POLICY)})

    def test_write_permission_is_rejected(self):
        doc = self.load_fixture("secure-pipeline.yml")
        doc["jobs"]["validate"]["permissions"] = {"contents": "write"}
        self.assertIn("PERM-003", {x["code"] for x in validate_workflow(doc, POLICY)})

    def test_top_level_write_permission_is_rejected(self):
        doc = self.load_fixture("secure-pipeline.yml")
        doc["permissions"] = {"contents": "write"}
        self.assertIn("PERM-003", {x["code"] for x in validate_workflow(doc, POLICY)})

    def test_oidc_write_without_trusted_event_guard_is_rejected(self):
        doc = self.load_fixture("secure-pipeline.yml")
        doc["jobs"]["validate"]["permissions"] = {"id-token": "write"}
        codes = {x["code"] for x in validate_workflow(doc, POLICY)}
        self.assertIn("OIDC-001", codes)

    def test_oidc_write_with_trusted_event_guard_is_allowed(self):
        doc = self.load_fixture("secure-pipeline.yml")
        doc["jobs"]["validate"]["permissions"] = {"id-token": "write"}
        doc["jobs"]["validate"]["if"] = "github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository"
        self.assertNotIn("OIDC-001", {x["code"] for x in validate_workflow(doc, POLICY)})

    def test_secret_interpolation_in_run_is_rejected(self):
        doc = self.load_fixture("secure-pipeline.yml")
        doc["jobs"]["validate"]["steps"][1]["run"] = 'echo "${{ secrets.TOKEN }}"'
        self.assertIn("SECRET-001", {x["code"] for x in validate_workflow(doc, POLICY)})


if __name__ == "__main__":
    unittest.main()
