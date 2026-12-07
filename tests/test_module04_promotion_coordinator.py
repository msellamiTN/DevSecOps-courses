import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.module_04_promotion_coordinator import PromotionCoordinator


NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
REQUEST = {"artifact_digest": "sha256:" + "a" * 64, "environment": "staging"}


class PromotionCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.coordinator = PromotionCoordinator(Path(self.temp.name) / "promotion.sqlite")

    def acquire(self, owner="worker-a", key="deploy-001", now=NOW, ttl=30, request=None):
        return self.coordinator.acquire(
            resource="securebank/staging", owner=owner, idempotency_key=key,
            request=request or REQUEST, ttl_seconds=ttl, now=now,
        )

    def test_first_claim_allocates_fencing_token_one(self):
        claim = self.acquire()
        self.assertEqual(claim["fencing_token"], 1)
        self.assertEqual(claim["state"], "IN_PROGRESS")

    def test_live_lease_excludes_second_owner(self):
        self.acquire()
        with self.assertRaisesRegex(RuntimeError, "PROMOTION_LEASE_HELD"):
            self.acquire(owner="worker-b", key="deploy-002")

    def test_expired_lease_recovery_increments_fencing_token(self):
        first = self.acquire(ttl=5)
        second = self.acquire(owner="worker-b", now=NOW + timedelta(seconds=6))
        self.assertEqual(second["fencing_token"], first["fencing_token"] + 1)
        self.assertEqual(second["idempotency_key"], first["idempotency_key"])

    def test_recovery_of_same_operation_keeps_idempotency_scope(self):
        first = self.acquire(ttl=5)
        recovered = self.acquire(owner="worker-b", now=NOW + timedelta(seconds=6))
        self.assertEqual(recovered["fencing_token"], first["fencing_token"] + 1)
        self.assertEqual(self.coordinator.status("deploy-001")["owner"], "worker-b")

    def test_stale_worker_cannot_complete_after_fencing_token_changes(self):
        first = self.acquire(ttl=5)
        self.acquire(owner="worker-b", now=NOW + timedelta(seconds=6))
        with self.assertRaisesRegex(RuntimeError, "STALE_OR_EXPIRED_FENCING_TOKEN"):
            self.coordinator.complete(
                resource="securebank/staging", owner="worker-a",
                idempotency_key="deploy-001", fencing_token=first["fencing_token"],
                result={"deployment": "old"},
                now=NOW + timedelta(seconds=7),
            )

    def test_idempotency_key_replay_returns_existing_operation(self):
        first = self.acquire()
        replay = self.acquire()
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["fencing_token"], first["fencing_token"])

    def test_idempotency_key_cannot_be_reused_for_different_request(self):
        self.acquire()
        with self.assertRaisesRegex(ValueError, "different request scope"):
            self.acquire(request={"artifact_digest": "sha256:" + "b" * 64})

    def test_completion_releases_lease_and_replays_result(self):
        claim = self.acquire()
        result = {"deployment_id": "training-42", "status": "promoted"}
        completed = self.coordinator.complete(
            resource="securebank/staging", owner="worker-a",
            idempotency_key="deploy-001", fencing_token=claim["fencing_token"],
            result=result, now=NOW + timedelta(seconds=1),
        )
        self.assertEqual(completed["state"], "SUCCEEDED")
        self.assertFalse(completed["replayed"])
        replay = self.coordinator.complete(
            resource="securebank/staging", owner="worker-a",
            idempotency_key="deploy-001", fencing_token=claim["fencing_token"],
            result={"ignored": True}, now=NOW + timedelta(seconds=2),
        )
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["result"], result)

    def test_expired_claim_cannot_complete_without_recovery(self):
        claim = self.acquire(ttl=5)
        with self.assertRaisesRegex(RuntimeError, "STALE_OR_EXPIRED_FENCING_TOKEN"):
            self.coordinator.complete(
                resource="securebank/staging", owner="worker-a",
                idempotency_key="deploy-001", fencing_token=claim["fencing_token"],
                result={"status": "promoted"}, now=NOW + timedelta(seconds=6),
            )

    def test_unknown_operation_status_is_explicit(self):
        self.assertEqual(self.coordinator.status("missing")["state"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
