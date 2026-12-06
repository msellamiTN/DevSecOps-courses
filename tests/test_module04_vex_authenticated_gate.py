import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.module_04_sbom_risk_gate import apply_authenticated_vex_decision


DIGEST = "sha256:" + "a" * 64
PURL = "pkg:npm/lodash@4.17.21"
VULN = "CVE-TRAINING-0001"


class AuthenticatedVexRiskGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.vex_path = root / "vex.json"
        self.payload_path = root / "approval.json"
        self.bundle_path = root / "sigstore.json"
        self.policy_path = root / "trust-policy.json"
        self.document = {
            "@context": "https://openvex.dev/ns/v0.2.0",
            "@id": "https://training.example.invalid/vex/securebank",
            "statements": [{
                "vulnerability": {"name": VULN},
                "products": [{"@id": PURL}],
                "status": "not_affected",
                "justification": "vulnerable_code_not_present",
            }],
        }
        for path, value in (
            (self.vex_path, self.document),
            (self.payload_path, {"verified": True, "approval": {"decision": "not_affected"}}),
            (self.bundle_path, {"mock": "bundle"}),
            (self.policy_path, {"vex_trust": {}}),
        ):
            path.write_text(json.dumps(value), encoding="utf-8")
        self.result = {
            "decision": "REJECT",
            "findings": [
                {"kind": "vulnerability", "id": VULN, "severity": "HIGH",
                 "product_purl": PURL, "decision": "REJECT"},
                {"kind": "vulnerability", "id": "CVE-OTHER", "severity": "CRITICAL",
                 "product_purl": PURL, "decision": "REJECT"},
                {"kind": "license", "id": "GPL-3.0", "severity": "HIGH",
                 "decision": "REJECT"},
            ],
        }
        self.verified = {
            "verified": True,
            "signature": {
                "signer_identity": "https://github.com/example/approval.yml@refs/heads/main",
                "oidc_issuer": "https://token.actions.githubusercontent.com",
            },
            "approval": {
                "approval_id": "approval-000000000001",
                "artifact_digest": DIGEST,
                "vulnerability_id": VULN,
                "product_purl": PURL,
                "decision": "not_affected",
                "justification": "vulnerable_code_not_present",
                "ticket_ref": "SEC-123",
            },
            "limitations": [],
        }

    def run_gate(self, result=None, verified=None):
        with patch("scripts.module_04_vex_signature_verify.verify_approval",
                   return_value=verified or self.verified) as verifier:
            evaluated = apply_authenticated_vex_decision(
                result or self.result, self.vex_path, self.payload_path,
                self.bundle_path, self.policy_path, DIGEST,
                now=datetime(2026, 12, 6, tzinfo=timezone.utc),
            )
        verifier.assert_called_once()
        return evaluated

    def test_verified_exact_scope_suppresses_only_matching_finding(self):
        result = self.run_gate()
        self.assertEqual(result["decision"], "REJECT")
        self.assertEqual(len(result["findings"]), 2)
        self.assertEqual(len(result["vex_suppressed_findings"]), 1)
        self.assertEqual(result["vex_suppressed_findings"][0]["severity"], "HIGH")
        self.assertEqual(result["vex_suppressed_findings"][0]["approval_ticket"], "SEC-123")

    def test_other_vulnerability_is_not_suppressed(self):
        findings = [dict(self.result["findings"][1])]
        result = self.run_gate(result={"decision": "REJECT", "findings": findings})
        self.assertEqual(result["decision"], "REJECT")
        self.assertEqual(len(result["findings"]), 1)
        self.assertEqual(result["vex_suppressed_findings"], [])

    def test_other_purl_is_not_suppressed(self):
        finding = dict(self.result["findings"][0], product_purl="pkg:npm/other@1.0.0")
        result = self.run_gate(result={"decision": "REJECT", "findings": [finding]})
        self.assertEqual(result["decision"], "REJECT")
        self.assertEqual(len(result["findings"]), 1)

    def test_other_artifact_digest_fails_closed(self):
        claims = dict(self.verified, approval=dict(self.verified["approval"], artifact_digest="sha256:" + "b" * 64))
        with self.assertRaisesRegex(ValueError, "not bound"):
            self.run_gate(verified=claims)

    def test_non_not_affected_approval_fails_closed(self):
        claims = dict(self.verified, approval=dict(self.verified["approval"], decision="affected"))
        with self.assertRaisesRegex(ValueError, "only verified not_affected"):
            self.run_gate(verified=claims)

    def test_unverified_or_forged_payload_does_not_suppress(self):
        with patch("scripts.module_04_vex_signature_verify.verify_approval",
                   side_effect=ValueError("Cosign signature verification failed")):
            with self.assertRaisesRegex(ValueError, "Cosign signature verification failed"):
                apply_authenticated_vex_decision(
                    self.result, self.vex_path, self.payload_path, self.bundle_path,
                    self.policy_path, DIGEST,
                )


if __name__ == "__main__":
    unittest.main()
