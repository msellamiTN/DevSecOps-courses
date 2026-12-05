import unittest
from scripts.module_03_finding_gate import evaluate, normalize

class FindingGateTests(unittest.TestCase):
    def test_semgrep_error_is_blocking_high(self):
        report = {"results": [{"check_id": "rule.x", "path": "app.py", "start": {"line": 4}, "extra": {"severity": "ERROR", "message": "unsafe"}}]}
        findings = normalize("semgrep", report)
        self.assertEqual(findings[0]["severity"], "HIGH")
        self.assertFalse(evaluate(findings)[0])

    def test_semgrep_info_is_non_blocking(self):
        findings = normalize("semgrep", {"results": [{"check_id": "rule.i", "extra": {"severity": "INFO"}}]})
        self.assertTrue(evaluate(findings)[0])

    def test_missing_semgrep_severity_fails_closed(self):
        findings = normalize("semgrep", {"results": [{"check_id": "rule.unknown", "extra": {}}]})
        self.assertEqual(findings[0]["severity"], "UNKNOWN")
        self.assertFalse(evaluate(findings)[0])

    def test_pip_audit_missing_severity_defaults_to_high(self):
        report = {"dependencies": [{"name": "demo", "version": "1.0", "vulns": [{"id": "PYSEC-TEST"}]}]}
        findings = normalize("pip-audit", report)
        self.assertEqual(findings[0]["severity"], "HIGH")
        self.assertFalse(evaluate(findings)[0])

    def test_zap_high_risk_is_blocking(self):
        report = {"site": [{"@name": "http://127.0.0.1", "alerts": [{"pluginid": "10021", "riskdesc": "High (High)", "name": "X-Content-Type-Options"}]}]}
        findings = normalize("zap", report)
        self.assertEqual(findings[0]["severity"], "HIGH")
        self.assertFalse(evaluate(findings)[0])

    def test_zap_low_risk_is_non_blocking(self):
        findings = normalize("zap", {"site": [{"alerts": [{"riskdesc": "Low (Medium)", "name": "Info"}]}]})
        self.assertTrue(evaluate(findings)[0])

    def test_missing_zap_risk_fails_closed(self):
        findings = normalize("zap", {"site": [{"alerts": [{"name": "Alert without risk metadata"}]}]})
        self.assertEqual(findings[0]["severity"], "UNKNOWN")
        self.assertFalse(evaluate(findings)[0])

    def test_empty_reports_pass(self):
        self.assertTrue(evaluate([])[0])

if __name__ == "__main__":
    unittest.main()
