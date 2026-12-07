import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from scripts.module_04_deployment_gateway import DeploymentGateway


RESOURCE = "securebank/staging"
REQUEST = {
    "artifact_digest": "sha256:" + "a" * 64,
    "environment": "staging",
    "manifest": {"replicas": 3, "image": "registry.example/app@sha256:" + "b" * 64},
}


class DeploymentGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "gateway.sqlite"
        self.gateway = DeploymentGateway(self.database)

    def apply(self, key="deploy-001", token=1, request=None):
        return self.gateway.apply(
            resource=RESOURCE, idempotency_key=key, fencing_token=token,
            request=request or REQUEST,
        )

    def test_applies_deployment_and_persists_fencing_token(self):
        result = self.apply()
        self.assertEqual(result["state"], "SUCCEEDED")
        self.assertFalse(result["replayed"])
        state = self.gateway.get_deployment(RESOURCE)
        self.assertEqual(state["highest_fencing_token"], 1)
        self.assertEqual(state["deployment"]["artifact_digest"], REQUEST["artifact_digest"])

    def test_exact_idempotent_replay_returns_original_result(self):
        first = self.apply()
        replay = self.apply()
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["deployment"], first["deployment"])
        self.assertEqual(len(self.gateway.pending_outbox()), 1)

    def test_idempotency_key_reuse_with_different_request_is_rejected(self):
        self.apply()
        changed = {**REQUEST, "artifact_digest": "sha256:" + "c" * 64}
        with self.assertRaisesRegex(ValueError, "different request scope"):
            self.apply(request=changed)

    def test_idempotency_key_reuse_for_other_resource_is_rejected(self):
        self.apply()
        with self.assertRaisesRegex(ValueError, "different request scope"):
            self.gateway.apply(resource="securebank/production",
                               idempotency_key="deploy-001", fencing_token=2,
                               request=REQUEST)

    def test_stale_fencing_token_is_rejected(self):
        self.apply(token=9)
        with self.assertRaisesRegex(RuntimeError, "STALE_FENCING_TOKEN"):
            self.apply(key="deploy-stale", token=8)

    def test_new_operation_requires_strictly_higher_fencing_token(self):
        self.apply(token=4)
        with self.assertRaisesRegex(RuntimeError, "STALE_FENCING_TOKEN"):
            self.apply(key="same-token-new-operation", token=4)

    def test_higher_fencing_token_advances_resource_state(self):
        self.apply(token=4)
        result = self.apply(key="deploy-002", token=5)
        self.assertEqual(result["fencing_token"], 5)
        self.assertEqual(self.gateway.get_deployment(RESOURCE)["highest_fencing_token"], 5)
        self.assertEqual(len(self.gateway.pending_outbox()), 2)

    def test_effect_operation_and_outbox_roll_back_atomically(self):
        db = sqlite3.connect(self.database)
        try:
            db.execute("""
                CREATE TRIGGER reject_outbox BEFORE INSERT ON deployment_outbox
                BEGIN SELECT RAISE(ABORT, 'injected outbox failure'); END;
            """)
            db.commit()
        finally:
            db.close()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "injected outbox failure"):
            self.apply()
        self.assertEqual(self.gateway.get_deployment(RESOURCE)["state"], "UNKNOWN")
        self.assertEqual(self.gateway.get_operation("deploy-001")["state"], "UNKNOWN")
        self.assertEqual(self.gateway.pending_outbox(), [])
        db = sqlite3.connect(self.database)
        try:
            db.execute("DROP TRIGGER reject_outbox")
            db.commit()
        finally:
            db.close()
        self.assertEqual(self.apply()["state"], "SUCCEEDED")

    def test_concurrent_same_token_claims_have_exactly_one_effect(self):
        count = 8
        barrier = Barrier(count)

        def worker(index):
            barrier.wait()
            try:
                return self.apply(key=f"parallel-{index}", token=11)["state"]
            except RuntimeError as exc:
                return str(exc)

        with ThreadPoolExecutor(max_workers=count) as pool:
            outcomes = list(pool.map(worker, range(count)))
        self.assertEqual(outcomes.count("SUCCEEDED"), 1)
        self.assertEqual(outcomes.count("STALE_FENCING_TOKEN"), count - 1)
        self.assertEqual(len(self.gateway.pending_outbox()), 1)

    def test_outbox_delivery_mark_is_idempotent(self):
        self.apply()
        event = self.gateway.pending_outbox()[0]
        self.assertTrue(self.gateway.mark_outbox_delivered(event["event_id"]))
        self.assertFalse(self.gateway.mark_outbox_delivered(event["event_id"]))
        self.assertEqual(self.gateway.pending_outbox(), [])

    def test_operation_status_supports_ambiguous_timeout_recovery(self):
        self.apply()
        status = self.gateway.get_operation("deploy-001")
        self.assertEqual(status["state"], "SUCCEEDED")
        replay = self.apply(token=2)
        self.assertTrue(replay["replayed"])
        self.assertEqual(len(self.gateway.pending_outbox()), 1)

    def test_invalid_artifact_digest_is_rejected(self):
        invalid = {**REQUEST, "artifact_digest": "sha256:NOT-A-DIGEST"}
        with self.assertRaisesRegex(ValueError, "lowercase sha256 digest"):
            self.apply(request=invalid)

    def test_non_finite_json_values_are_rejected(self):
        invalid = {**REQUEST, "unsafe": float("nan")}
        with self.assertRaises(ValueError):
            self.apply(request=invalid)


if __name__ == "__main__":
    unittest.main()
