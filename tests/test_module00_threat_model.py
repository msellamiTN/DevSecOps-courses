from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.module_00.threat_model_gate import validate_model

ROOT = Path(__file__).resolve().parents[1]


class ThreatModelGateTests(unittest.TestCase):
    def load(self, name):
        return json.loads((ROOT / f"labs/L00-02-threat-modeling/fixtures/{name}").read_text())

    def test_valid_stride_model_passes(self):
        self.assertEqual([], validate_model(self.load("securebank-threat-model.json")))

    def test_incomplete_model_fails_with_actionable_findings(self):
        codes = {item["code"] for item in validate_model(self.load("incomplete-threat-model.json"))}
        self.assertTrue({"THREAT-005", "THREAT-006", "THREAT-007", "THREAT-004", "RISK-003", "RISK-004"} <= codes)

    def test_duplicate_threat_ids_are_rejected(self):
        model = self.load("securebank-threat-model.json")
        model["threats"][1]["id"] = model["threats"][0]["id"]
        self.assertIn("THREAT-009", {item["code"] for item in validate_model(model)})

    def test_invalid_stride_category_is_rejected(self):
        model = self.load("securebank-threat-model.json")
        model["threats"][0]["stride"] = "Privilege Escalation"
        self.assertIn("THREAT-003", {item["code"] for item in validate_model(model)})

    def test_risk_score_must_match_impact_times_likelihood(self):
        model = self.load("securebank-threat-model.json")
        model["threats"][0]["risk_score"] = 1
        self.assertIn("RISK-003", {item["code"] for item in validate_model(model)})


if __name__ == "__main__":
    unittest.main()
