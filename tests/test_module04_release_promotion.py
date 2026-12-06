import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.module_04_vex_approval_registry import ApprovalRegistry
from scripts.module_04_release_promotion import (\n    evaluate_promotion, evaluate_promotion_from_database, final_recheck_before_promotion,\n)


NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
DIGEST = "sha256:" + "a" * 64
APPROVAL_ID = "approval-training-000002"
SCOPE = {
    "approval_id": APPROVAL_ID,
    "artifact_digest": DIGEST,
    "vulnerability_id": "CVE-TRAINING-0002",
    "product_purl": "pkg:pypi/requests@2.31.0",
}


def verified_evidence(expires_at=None):
    return {
        "verified": True,
        "signature": {
            "verified": True,
            "signer_identity": "https://approval.example.invalid/workload",
            "oidc_issuer": "https://issuer.example.invalid",
            "payload_sha256": "c" * 64,
        },
        "approval": {
            **SCOPE,
            "decision": "not_affected",
            "justification": "vulnerable_code_not_present",
            "ticket_ref": "SEC-124",
            "approver_subject": "user:approver",
            "approver_role": "product-security-approver",
            "issued_at": (NOW - timedelta(hours=1)).isoformat(),
            "expires_at": (expires_at or NOW + timedelta(days=2)).isoformat(),
            "policy_version": "v1",
        },
    }


class ReleasePromotionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.registry = ApprovalRegistry(Path(self.temp.name) / "registry.sqlite")

    def test_all_gates_and_exact_active_approval_pass(self):
        self.registry.register_verified(verified_evidence())
        result = evaluate_promotion(True, [SCOPE], self.registry, now=NOW)
        self.assertEqual(result["decision"], "PASS")
        self.assertEqual(result["reason_codes"], ["ALL_RELEASE_GATES_SATISFIED"])

    def test_missing_registry_record_holds_release(self):
        result = evaluate_promotion(True, [SCOPE], self.registry, now=NOW)
        self.assertEqual(result["decision"], "HOLD")
        self.assertIn("APPROVAL_UNKNOWN", result["reason_codes"])

    def test_expired_approval_holds_release(self):
        self.registry.register_verified(verified_evidence(NOW - timedelta(seconds=1)))
        result = evaluate_promotion(True, [SCOPE], self.registry, now=NOW)
        self.assertEqual(result["decision"], "HOLD")
        self.assertIn("APPROVAL_EXPIRED", result["reason_codes"])

    def test_revoked_approval_produces_revoke_state(self):
        self.registry.register_verified(verified_evidence())
        self.registry.revoke(APPROVAL_ID, "user:admin", "risk changed", "SEC-REV-14")
        result = evaluate_promotion(True, [SCOPE], self.registry, now=NOW)
        self.assertEqual(result["decision"], "REVOKE")
        self.assertIn("APPROVAL_REVOKED", result["reason_codes"])

    def test_scope_mismatch_rejects_release(self):
        self.registry.register_verified(verified_evidence())
        changed = dict(SCOPE, artifact_digest="sha256:" + "d" * 64)
        result = evaluate_promotion(True, [changed], self.registry, now=NOW)
        self.assertEqual(result["decision"], "REJECT")
        self.assertIn("APPROVAL_SCOPE_MISMATCH", result["reason_codes"])

    def test_base_evidence_unavailable_holds(self):
        self.assertEqual(evaluate_promotion(None, [], self.registry)["decision"], "HOLD")

    def test_failed_base_evidence_rejects(self):
        self.assertEqual(evaluate_promotion(False, [], self.registry)["decision"], "REJECT")

    def test_revocation_between_initial_gate_and_final_recheck_blocks_promotion(self):
        self.registry.register_verified(verified_evidence())
        initial = evaluate_promotion(True, [SCOPE], self.registry, now=NOW)
        self.assertEqual(initial["decision"], "PASS")
        self.registry.revoke(APPROVAL_ID, "user:admin", "new exploit evidence", "SEC-REV-99")
        final = final_recheck_before_promotion(initial, True, [SCOPE], self.registry, now=NOW)
        self.assertEqual(final["decision"], "REVOKE")
        self.assertTrue(final["final_recheck"])

    def test_final_recheck_refuses_when_initial_gate_did_not_pass(self):
        result = final_recheck_before_promotion({"decision": "HOLD"}, True, [SCOPE],
                                                self.registry, now=NOW)
        self.assertEqual(result["decision"], "HOLD")
        self.assertIn("INITIAL_GATE_NOT_PASSED", result["reason_codes"])

    def test_corrupt_registry_fails_closed_to_hold(self):
        corrupt = Path(self.temp.name) / "corrupt.sqlite"
        corrupt.write_bytes(b"not a sqlite database")
        result = evaluate_promotion_from_database(True, [SCOPE], corrupt, now=NOW)
        self.assertEqual(result["decision"], "HOLD")
        self.assertIn("REGISTRY_UNAVAILABLE_OR_CORRUPT", result["reason_codes"])

    def test_registry_database_path_unavailable_fails_closed(self):
        blocker = Path(self.temp.name) / "not-a-directory"
        blocker.write_text("file blocks directory creation", encoding="utf-8")
        unavailable = blocker / "registry.sqlite"
        result = evaluate_promotion_from_database(True, [SCOPE], unavailable, now=NOW)
        self.assertEqual(result["decision"], "HOLD")
        self.assertIn("REGISTRY_UNAVAILABLE_OR_CORRUPT", result["reason_codes"])

    def test_no_vex_exception_required_can_pass_when_base_evidence_passes(self):
        result = evaluate_promotion(True, [], self.registry, now=NOW)
        self.assertEqual(result["decision"], "PASS")


if __name__ == "__main__":
    unittest.main()
