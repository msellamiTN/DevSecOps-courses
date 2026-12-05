import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "module-02"))
from policy_gate import evaluate


class PolicyGateTests(unittest.TestCase):
    def setUp(self):
        self.empty_exceptions = {"exceptions": []}

    def report(self, *, vulnerabilities=None, misconfigurations=None, secrets=None):
        return {
            "Results": [{
                "Target": "securebank-api",
                "Vulnerabilities": vulnerabilities or [],
                "Misconfigurations": misconfigurations or [],
                "Secrets": secrets or [],
            }]
        }

    def test_high_vulnerability_blocks(self):
        report = self.report(vulnerabilities=[{
            "VulnerabilityID": "CVE-2099-1000", "Severity": "HIGH"
        }])
        blocked, excepted = evaluate(report, self.empty_exceptions, date(2026, 12, 5))
        self.assertEqual(len(blocked), 1)
        self.assertEqual(excepted, [])

    def test_medium_vulnerability_does_not_block(self):
        report = self.report(vulnerabilities=[{
            "VulnerabilityID": "CVE-2099-1001", "Severity": "MEDIUM"
        }])
        blocked, _ = evaluate(report, self.empty_exceptions, date(2026, 12, 5))
        self.assertEqual(blocked, [])

    def test_secret_always_blocks(self):
        report = self.report(secrets=[{"RuleID": "generic-api-key"}])
        blocked, _ = evaluate(report, self.empty_exceptions, date(2026, 12, 5))
        self.assertEqual(blocked[0]["severity"], "CRITICAL")

    def test_high_misconfiguration_blocks(self):
        report = self.report(misconfigurations=[{
            "ID": "AVD-KSV-0001", "Severity": "CRITICAL"
        }])
        blocked, _ = evaluate(report, self.empty_exceptions, date(2026, 12, 5))
        self.assertEqual(len(blocked), 1)

    def test_exact_active_exception_is_accepted(self):
        key = "vulnerability:securebank-api:CVE-2099-1000"
        report = self.report(vulnerabilities=[{
            "VulnerabilityID": "CVE-2099-1000", "Severity": "HIGH"
        }])
        exceptions = {"exceptions": [{
            "finding_key": key,
            "expires_on": "2026-12-31",
            "owner": "platform-team",
            "reviewer": "security-team",
            "rationale": "Temporary vendor patch delay",
            "compensating_control": "Private network and runtime egress restriction"
        }]}
        blocked, excepted = evaluate(report, exceptions, date(2026, 12, 5))
        self.assertEqual(blocked, [])
        self.assertEqual(len(excepted), 1)

    def test_expired_exception_does_not_apply(self):
        key = "vulnerability:securebank-api:CVE-2099-1000"
        report = self.report(vulnerabilities=[{
            "VulnerabilityID": "CVE-2099-1000", "Severity": "HIGH"
        }])
        exceptions = {"exceptions": [{
            "finding_key": key,
            "expires_on": "2026-12-04",
            "owner": "platform-team",
            "reviewer": "security-team",
            "rationale": "Temporary vendor patch delay",
            "compensating_control": "Private network and runtime egress restriction"
        }]}
        blocked, excepted = evaluate(report, exceptions, date(2026, 12, 5))
        self.assertEqual(len(blocked), 1)
        self.assertEqual(excepted, [])

    def test_wildcard_exception_is_rejected(self):
        key = "vulnerability:*:CVE-2099-1000"
        exceptions = {"exceptions": [{
            "finding_key": key,
            "expires_on": "2026-12-31",
            "owner": "platform-team",
            "reviewer": "security-team",
            "rationale": "Temporary",
            "compensating_control": "Network isolation"
        }]}
        with self.assertRaises(ValueError):
            evaluate(self.report(), exceptions, date(2026, 12, 5))


if __name__ == "__main__":
    unittest.main()
