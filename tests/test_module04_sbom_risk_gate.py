import copy
import unittest

from scripts.module_04_sbom_risk_gate import evaluate


class SbomRiskGateTests(unittest.TestCase):
    def setUp(self):
        self.cdx = {
            "bomFormat": "CycloneDX",
            "components": [
                {"name": "securebank-api", "version": "1.0",
                 "licenses": [{"license": {"id": "Apache-2.0"}}]},
                {"name": "runtime-lib", "version": "2.0",
                 "licenses": [{"license": {"name": "MIT"}}]},
            ],
        }
        self.vulns = {"Results": [{"Target": "image", "Vulnerabilities": [
            {"VulnerabilityID": "CVE-TRAINING-LOW", "Severity": "LOW"}
        ]}]}
        self.policy = {
            "blocked_severities": ["HIGH", "CRITICAL"],
            "denied_licenses": ["AGPL-3.0-only", "GPL-3.0-only", "SSPL-1.0"],
            "unknown_license_action": "warn",
        }

    def test_clean_inventory_passes(self):
        result = evaluate(self.cdx, self.vulns, self.policy)
        self.assertEqual(result["decision"], "PASS")
        self.assertEqual(result["component_count"], 2)

    def test_high_vulnerability_rejected(self):
        report = copy.deepcopy(self.vulns)
        report["Results"][0]["Vulnerabilities"].append(
            {"VulnerabilityID": "CVE-TRAINING-HIGH", "Severity": "HIGH"})
        self.assertEqual(evaluate(self.cdx, report, self.policy)["decision"], "REJECT")

    def test_critical_vulnerability_rejected(self):
        report = {"Results": [{"Vulnerabilities": [
            {"VulnerabilityID": "CVE-TRAINING-CRITICAL", "Severity": "CRITICAL"}]}]}
        self.assertEqual(evaluate(self.cdx, report, self.policy)["decision"], "REJECT")

    def test_unknown_severity_rejected_even_when_not_configured(self):
        report = {"Results": [{"Vulnerabilities": [
            {"VulnerabilityID": "CVE-TRAINING-UNKNOWN", "Severity": "UNKNOWN"}]}]}
        self.assertEqual(evaluate(self.cdx, report, self.policy)["decision"], "REJECT")

    def test_missing_severity_fails_closed(self):
        report = {"Results": [{"Vulnerabilities": [
            {"VulnerabilityID": "CVE-TRAINING-MISSING"}]}]}
        with self.assertRaisesRegex(ValueError, "severity"):
            evaluate(self.cdx, report, self.policy)

    def test_missing_vulnerability_id_fails_closed(self):
        report = {"Results": [{"Vulnerabilities": [{"Severity": "LOW"}]}]}
        with self.assertRaisesRegex(ValueError, "identifier"):
            evaluate(self.cdx, report, self.policy)

    def test_denied_license_rejected(self):
        cdx = copy.deepcopy(self.cdx)
        cdx["components"][0]["licenses"] = [{"license": {"id": "GPL-3.0-only"}}]
        self.assertEqual(evaluate(cdx, self.vulns, self.policy)["decision"], "REJECT")

    def test_license_expression_compared_as_exact_expression(self):
        cdx = copy.deepcopy(self.cdx)
        cdx["components"][0]["licenses"] = [{"expression": "MIT OR Apache-2.0"}]
        self.assertEqual(evaluate(cdx, self.vulns, self.policy)["decision"], "PASS")

    def test_unknown_license_warns_by_default(self):
        cdx = copy.deepcopy(self.cdx)
        cdx["components"][0].pop("licenses")
        result = evaluate(cdx, self.vulns, self.policy)
        self.assertEqual(result["decision"], "PASS")
        self.assertEqual(len(result["unknown_license_components"]), 1)

    def test_unknown_license_can_be_rejected(self):
        cdx = copy.deepcopy(self.cdx)
        cdx["components"][0].pop("licenses")
        policy = copy.deepcopy(self.policy)
        policy["unknown_license_action"] = "reject"
        self.assertEqual(evaluate(cdx, self.vulns, policy)["decision"], "REJECT")

    def test_empty_inventory_rejected(self):
        cdx = {"bomFormat": "CycloneDX", "components": []}
        with self.assertRaisesRegex(ValueError, "empty"):
            evaluate(cdx, self.vulns, self.policy)

    def test_empty_trivy_results_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            evaluate(self.cdx, {"Results": []}, self.policy)

    def test_malformed_report_rejected(self):
        with self.assertRaisesRegex(ValueError, "Results"):
            evaluate(self.cdx, {}, self.policy)

    def test_unknown_license_action_rejected(self):
        policy = copy.deepcopy(self.policy)
        policy["unknown_license_action"] = "ignore"
        with self.assertRaisesRegex(ValueError, "unknown_license_action"):
            evaluate(self.cdx, self.vulns, policy)


if __name__ == "__main__":
    unittest.main()
