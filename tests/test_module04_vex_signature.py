import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

from scripts.module_04_vex_signature_verify import (
    validate_payload, verify_approval, verify_cosign,
)


class VexSignatureVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.payload_path = self.root / "approval.json"
        self.bundle_path = self.root / "approval.bundle.json"
        self.vex_path = self.root / "vex.json"
        self.policy_path = self.root / "trust.json"
        self.artifact_digest = "sha256:" + "a" * 64
        self.impact = "The vulnerable code path is excluded from this release."
        self.vex = {
            "@context": "https://openvex.dev/ns/v0.2.0",
            "@id": "https://training.example.invalid/vex/release-1",
            "author": "SecureBank Product Security",
            "timestamp": "2026-12-06T10:00:00Z",
            "version": "1.0.0",
            "statements": [{
                "vulnerability": {"name": "CVE-TRAINING-0001"},
                "products": [{"@id": "pkg:npm/lodash@4.17.21"}],
                "status": "not_affected",
                "justification": "vulnerable_code_not_present",
                "impact_statement": self.impact,
            }],
        }
        vex_bytes = json.dumps(self.vex, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        self.payload = {
            "schema_version": "data2ai.vex-approval/v1",
            "approval_id": "approval-2026-000001",
            "vex_document_sha256": hashlib.sha256(vex_bytes).hexdigest(),
            "vulnerability_id": "CVE-TRAINING-0001",
            "product_purl": "pkg:npm/lodash@4.17.21",
            "artifact_digest": self.artifact_digest,
            "decision": "not_affected",
            "justification": "vulnerable_code_not_present",
            "impact_statement_sha256": hashlib.sha256(self.impact.encode()).hexdigest(),
            "requester_subject": "user:requester-01",
            "approver_subject": "user:approver-02",
            "approver_role": "product-security-approver",
            "issued_at": "2026-12-06T10:00:00Z",
            "not_before": "2026-12-06T10:00:00Z",
            "expires_at": "2026-12-20T10:00:00Z",
            "ticket_ref": "SEC-2026-001",
            "rationale": "The vulnerable code path is not present in the release artifact.",
            "compensating_control": "Build regression test verifies excluded code path.",
            "policy_version": "vex-trust-1.0",
        }
        self.policy = {
            "vex_trust": {
                "schema_version": "data2ai.vex-trust-policy/v1",
                "cosign_binary": "cosign",
                "expected_signer_identity": "https://approval.example.invalid/identities/vex-service",
                "expected_oidc_issuer": "https://issuer.example.invalid",
                "allowed_approver_roles": ["product-security-approver"],
                "accepted_justifications": ["vulnerable_code_not_present"],
                "maximum_approval_lifetime_seconds": 2592000,
                "require_distinct_requester_and_approver": True,
                "require_transparency_bundle": True,
            }
        }
        self.write_inputs()

    def tearDown(self):
        self.temp.cleanup()

    def write_inputs(self):
        self.payload_path.write_text(json.dumps(self.payload), encoding="utf-8")
        self.bundle_path.write_text('{"verificationMaterial":{"mock":true}}', encoding="utf-8")
        self.vex_path.write_text(json.dumps(self.vex), encoding="utf-8")
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")

    def good_runner(self, command, **kwargs):
        self.assertIn("--certificate-identity", command)
        self.assertIn(self.policy["vex_trust"]["expected_signer_identity"], command)
        self.assertIn("--certificate-oidc-issuer", command)
        self.assertIn(self.policy["vex_trust"]["expected_oidc_issuer"], command)
        return Mock(returncode=0, stdout="Verified OK", stderr="")

    def test_valid_signed_approval_is_accepted(self):
        result = verify_approval(
            self.payload_path, self.bundle_path, self.vex_path, self.policy_path,
            self.artifact_digest, runner=self.good_runner,
            now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc),
        )
        self.assertTrue(result["verified"])
        self.assertEqual(result["approval"]["approver_role"], "product-security-approver")
        self.assertTrue(result["signature"]["verified"])

    def test_cosign_failure_is_rejected(self):
        runner = Mock(return_value=Mock(returncode=1, stdout="", stderr="bad signature"))
        with self.assertRaisesRegex(ValueError, "Cosign signature verification failed"):
            verify_approval(self.payload_path, self.bundle_path, self.vex_path,
                            self.policy_path, self.artifact_digest, runner=runner)

    def test_wrong_artifact_digest_rejected(self):
        with self.assertRaisesRegex(ValueError, "artifact digest"):
            validate_payload(self.payload, self.policy["vex_trust"], self.vex,
                             "sha256:" + "b" * 64,
                             now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc))

    def test_vex_document_substitution_rejected(self):
        changed = dict(self.vex)
        changed["author"] = "attacker"
        with self.assertRaisesRegex(ValueError, "VEX document digest"):
            validate_payload(self.payload, self.policy["vex_trust"], changed,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc))

    def test_vulnerability_substitution_rejected(self):
        payload = dict(self.payload, vulnerability_id="CVE-OTHER")
        with self.assertRaisesRegex(ValueError, "exactly one VEX"):
            validate_payload(payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc))

    def test_purl_substitution_rejected(self):
        payload = dict(self.payload, product_purl="pkg:npm/other@1.0.0")
        with self.assertRaisesRegex(ValueError, "exactly one VEX"):
            validate_payload(payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc))

    def test_self_approval_rejected(self):
        payload = dict(self.payload, approver_subject=self.payload["requester_subject"])
        with self.assertRaisesRegex(ValueError, "must be different"):
            validate_payload(payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc))

    def test_unauthorized_role_rejected(self):
        payload = dict(self.payload, approver_role="developer")
        with self.assertRaisesRegex(ValueError, "not authorized"):
            validate_payload(payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc))

    def test_expired_approval_rejected(self):
        with self.assertRaisesRegex(ValueError, "expired"):
            validate_payload(self.payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 21, tzinfo=timezone.utc))

    def test_future_approval_rejected(self):
        with self.assertRaisesRegex(ValueError, "issued in the future"):
            validate_payload(self.payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 5, tzinfo=timezone.utc))

    def test_not_yet_valid_approval_rejected(self):
        payload = dict(self.payload, not_before="2026-12-07T00:00:00Z")
        with self.assertRaisesRegex(ValueError, "not yet valid"):
            validate_payload(payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, tzinfo=timezone.utc))

    def test_excessive_lifetime_rejected(self):
        payload = dict(self.payload, expires_at="2027-02-01T10:00:00Z")
        with self.assertRaisesRegex(ValueError, "lifetime exceeds"):
            validate_payload(payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, tzinfo=timezone.utc))

    def test_affected_status_rejected(self):
        vex = json.loads(json.dumps(self.vex))
        vex["statements"][0]["status"] = "affected"
        payload = dict(self.payload)
        payload["vex_document_sha256"] = hashlib.sha256(
            json.dumps(vex, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        with self.assertRaisesRegex(ValueError, "not_affected"):
            validate_payload(payload, self.policy["vex_trust"], vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, tzinfo=timezone.utc))

    def test_unknown_payload_field_rejected(self):
        payload = dict(self.payload, untrusted_verified=True)
        with self.assertRaisesRegex(ValueError, "strict v1 contract"):
            validate_payload(payload, self.policy["vex_trust"], self.vex,
                             self.artifact_digest,
                             now=datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc))

    def test_missing_cosign_bundle_rejected(self):
        self.bundle_path.unlink()
        with self.assertRaisesRegex(ValueError, "bundle is missing"):
            verify_cosign(self.payload_path, self.bundle_path,
                          self.policy["vex_trust"], runner=self.good_runner)

    def test_unconstrained_signer_policy_rejected(self):
        trust = dict(self.policy["vex_trust"], expected_signer_identity="*")
        with self.assertRaisesRegex(ValueError, "exact HTTPS signer identity"):
            verify_cosign(self.payload_path, self.bundle_path, trust, runner=self.good_runner)


if __name__ == "__main__":
    unittest.main()
