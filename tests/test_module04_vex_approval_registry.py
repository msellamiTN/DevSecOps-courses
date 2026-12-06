import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.module_04_vex_approval_registry import (
    ApprovalRegistry, create_audit_checkpoint, verify_audit_checkpoint,
)


DIGEST = "sha256:" + "a" * 64
APPROVAL_ID = "approval-training-000001"


def evidence(expires_at=None):
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    return {
        "verified": True,
        "signature": {
            "verified": True,
            "signer_identity": "https://approval.example.invalid/workload",
            "oidc_issuer": "https://issuer.example.invalid",
            "payload_sha256": "b" * 64,
        },
        "approval": {
            "approval_id": APPROVAL_ID,
            "artifact_digest": DIGEST,
            "vulnerability_id": "CVE-TRAINING-0001",
            "product_purl": "pkg:npm/lodash@4.17.21",
            "decision": "not_affected",
            "justification": "vulnerable_code_not_present",
            "ticket_ref": "SEC-123",
            "approver_subject": "user:security-approver",
            "approver_role": "product-security-approver",
            "issued_at": (now - timedelta(hours=1)).isoformat(),
            "expires_at": (expires_at or now + timedelta(days=10)).isoformat(),
            "policy_version": "v1",
        },
    }


class VexApprovalRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "approvals.sqlite"
        self.registry = ApprovalRegistry(self.db_path)

    def test_verified_approval_registers_and_audit_chain_validates(self):
        record = self.registry.register_verified(evidence())
        self.assertEqual(record["status"], "ACTIVE")
        self.assertEqual(record["signer_identity"], "https://approval.example.invalid/workload")
        self.assertTrue(self.registry.verify_audit_chain()["valid"])

    def test_duplicate_approval_id_is_rejected_as_replay(self):
        self.registry.register_verified(evidence())
        with self.assertRaisesRegex(ValueError, "duplicate approval_id"):
            self.registry.register_verified(evidence())

    def test_self_asserted_verified_boolean_without_signature_evidence_rejected(self):
        with self.assertRaisesRegex(ValueError, "claims are incomplete"):
            self.registry.register_verified({"verified": True, "approval": {}, "signature": {}})

    def test_expired_approval_is_not_active(self):
        now = datetime(2026, 12, 6, tzinfo=timezone.utc)
        self.registry.register_verified(evidence(now - timedelta(seconds=1)))
        self.assertEqual(self.registry.lookup(APPROVAL_ID, now=now)["status"], "EXPIRED")

    def test_revocation_is_append_only_and_visible(self):
        self.registry.register_verified(evidence())
        record = self.registry.revoke(APPROVAL_ID, "user:security-admin",
                                      "approval superseded", "SEC-REV-12")
        self.assertEqual(record["status"], "REVOKED")
        self.assertEqual(record["revocation"]["details"]["revocation_ref"], "SEC-REV-12")
        self.assertTrue(self.registry.verify_audit_chain()["valid"])
        with self.assertRaisesRegex(ValueError, "already revoked"):
            self.registry.revoke(APPROVAL_ID, "user:security-admin", "duplicate", "SEC-REV-13")

    def test_concurrent_revocation_allows_exactly_one_winner(self):
        self.registry.register_verified(evidence())

        def attempt(index):
            try:
                self.registry.revoke(
                    APPROVAL_ID, f"user:admin-{index}", "concurrent revocation",
                    f"SEC-REV-CONCURRENT-{index}",
                )
                return "success"
            except ValueError:
                return "rejected"

        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(attempt, range(8)))
        self.assertEqual(outcomes.count("success"), 1)
        self.assertEqual(outcomes.count("rejected"), 7)
        self.assertEqual(self.registry.lookup(APPROVAL_ID)["status"], "REVOKED")
        self.assertTrue(self.registry.verify_audit_chain()["valid"])

    def test_unknown_approval_returns_unknown(self):
        self.assertEqual(self.registry.lookup("missing-id")["status"], "UNKNOWN")

    def test_approval_rows_are_immutable(self):
        self.registry.register_verified(evidence())
        with sqlite3.connect(self.db_path) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE approvals SET ticket_ref='FORGED' WHERE approval_id=?",
                           (APPROVAL_ID,))
        db.close()

    def test_external_checkpoint_matches_current_audit_head(self):
        self.registry.register_verified(evidence())
        checkpoint = Path(self.temp.name) / "external-anchor.json"
        created = create_audit_checkpoint(self.registry, checkpoint)
        verified = verify_audit_checkpoint(self.registry, checkpoint)
        self.assertEqual(created["event_count"], 1)
        self.assertTrue(verified["valid"])
        self.assertEqual(verified["reason"], "CHECKPOINT_MATCH")

    def test_external_checkpoint_detects_valid_chain_truncation(self):
        self.registry.register_verified(evidence())
        self.registry.revoke(APPROVAL_ID, "user:security-admin", "test", "SEC-REV-ANCHOR")
        checkpoint = Path(self.temp.name) / "external-anchor.json"
        create_audit_checkpoint(self.registry, checkpoint)
        # Simulate a privileged attacker deleting the tail and removing the
        # local append-only trigger. The remaining prefix is internally valid.
        with sqlite3.connect(self.db_path) as db:
            db.execute("DROP TRIGGER audit_no_delete")
            db.execute("DELETE FROM audit_events WHERE sequence=2")
        db.close()
        result = verify_audit_checkpoint(self.registry, checkpoint)
        self.assertFalse(result["valid"])
        self.assertEqual(result["reason"], "CHECKPOINT_MISMATCH")
        self.assertEqual(result["current_event_count"], 1)
        self.assertEqual(result["checkpoint_event_count"], 2)

    def test_checkpoint_creation_refuses_overwrite(self):
        checkpoint = Path(self.temp.name) / "external-anchor.json"
        create_audit_checkpoint(self.registry, checkpoint)
        with self.assertRaises(FileExistsError):
            create_audit_checkpoint(self.registry, checkpoint)

    def test_malformed_checkpoint_fails_closed(self):
        checkpoint = Path(self.temp.name) / "bad-anchor.json"
        checkpoint.write_text('{"schema_version": 1}', encoding="utf-8")
        result = verify_audit_checkpoint(self.registry, checkpoint)
        self.assertFalse(result["valid"])
        self.assertEqual(result["reason"], "CHECKPOINT_SCHEMA_INVALID")

    def test_audit_chain_detects_out_of_band_database_tampering(self):
        self.registry.register_verified(evidence())
        with sqlite3.connect(self.db_path) as db:
            db.execute("DROP TRIGGER audit_no_update")
            db.execute("UPDATE audit_events SET event_json='{}' WHERE sequence=1")
        db.close()
        result = self.registry.verify_audit_chain()
        self.assertFalse(result["valid"])
        self.assertEqual(result["sequence"], 1)


if __name__ == "__main__":
    unittest.main()
