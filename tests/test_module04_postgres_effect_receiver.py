import os
import threading
import time
import unittest
from pathlib import Path

try:
    import psycopg
except ImportError:
    psycopg = None

from scripts.module_04_postgres_effect_receiver import (
    PostgresEffectReceiver, StalePromotionEffect
)
from scripts.module_04_postgres_gateway import PostgresPromotionGateway


@unittest.skipUnless(os.getenv("DATA2AI_POSTGRES_TEST_DSN") and psycopg,
                     "PostgreSQL integration DSN/psycopg not configured")
class PostgresEffectReceiverIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dsn = os.environ["DATA2AI_POSTGRES_TEST_DSN"]
        root = Path(__file__).parents[1]
        with psycopg.connect(cls.dsn) as db:
            db.execute((root / "infra/postgres/module-04-promotion-gateway/001_schema.sql").read_text())
            db.execute((root / "infra/postgres/module-04-promotion-gateway/002_effect_receipts.sql").read_text())
            db.execute("TRUNCATE promotion_effects, promotion_outbox, promotion_operations, promotion_fencing")

    def setUp(self):
        self.gateway = PostgresPromotionGateway(lambda: psycopg.connect(self.dsn))
        self.receiver = PostgresEffectReceiver(lambda: psycopg.connect(self.dsn))
        self.request = {"artifact_digest": "sha256:" + "e" * 64, "environment": "staging"}
        self.deployment = {
            "metadata": {"name": "securebank", "annotations": {
                "supplychain.data2ai.io/promotion-request-uid": "promotion-uid-1"
            }},
            "spec": {"template": {"spec": {"containers": [{
                "name": "app",
                "image": "registry.invalid/app@sha256:" + "e" * 64
            }]}}},
        }

    def accepted(self, resource, key, token):
        return self.gateway.apply(resource=resource, idempotency_key=key,
                                  fencing_token=token, request=self.request)

    def test_stale_effect_is_rejected_after_newer_promotion_acceptance(self):
        self.accepted("effect/stale", "old", 4)
        self.accepted("effect/stale", "new", 5)
        called = []
        with self.assertRaisesRegex(StalePromotionEffect, "STALE_OR_UNKNOWN"):
            self.receiver.apply(
                resource="effect/stale", idempotency_key="old", fencing_token=4,
                request_sha256=__import__("hashlib").sha256(
                    __import__("json").dumps(self.request, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
                ).hexdigest(),
                deployment=self.deployment,
                apply_deployment=lambda target: called.append(target) or {"uid": "dep-1"}
            )
        self.assertEqual(called, [])

    def test_effect_receipt_makes_retry_idempotent(self):
        accepted = self.accepted("effect/replay", "effect-once", 8)
        request_hash = accepted["deployment"]["request_sha256"]
        calls = []
        def apply(target):
            calls.append(target)
            return {"uid": "deployment-123", "resourceVersion": "19"}
        first = self.receiver.apply(resource="effect/replay", idempotency_key="effect-once",
                                    fencing_token=8, request_sha256=request_hash,
                                    deployment=self.deployment, apply_deployment=apply)
        second = self.receiver.apply(resource="effect/replay", idempotency_key="effect-once",
                                     fencing_token=8, request_sha256=request_hash,
                                     deployment=self.deployment, apply_deployment=apply)
        self.assertFalse(first["replayed"])
        self.assertTrue(second["replayed"])
        self.assertEqual(len(calls), 1)

    def test_same_resource_new_acceptance_waits_for_effect_lock(self):
        accepted = self.accepted("effect/serial", "effect-serial", 10)
        request_hash = accepted["deployment"]["request_sha256"]
        entered = threading.Event()
        release = threading.Event()
        newer_done = threading.Event()
        errors = []

        def effect():
            try:
                self.receiver.apply(resource="effect/serial", idempotency_key="effect-serial",
                                    fencing_token=10, request_sha256=request_hash,
                                    deployment=self.deployment,
                                    apply_deployment=lambda target: (
                                        entered.set(), release.wait(5),
                                        {"uid": "deployment-serial"}
                                    )[-1])
            except Exception as exc:
                errors.append(exc)

        def newer():
            try:
                self.accepted("effect/serial", "effect-newer", 11)
                newer_done.set()
            except Exception as exc:
                errors.append(exc)

        effect_thread = threading.Thread(target=effect)
        effect_thread.start()
        self.assertTrue(entered.wait(5))
        newer_thread = threading.Thread(target=newer)
        newer_thread.start()
        time.sleep(0.2)
        self.assertFalse(newer_done.is_set(), "new fencing token must wait for effect lock")
        release.set()
        effect_thread.join(5)
        newer_thread.join(5)
        self.assertFalse(errors, errors)
        self.assertTrue(newer_done.is_set())


class PostgresEffectReceiverValidationTests(unittest.TestCase):
    def setUp(self):
        self.receiver = PostgresEffectReceiver(lambda: self.fail("DB must not be opened"))
        self.valid = dict(resource="svc/prod", idempotency_key="k", fencing_token=1,
                          request_sha256="a" * 64, deployment={}, apply_deployment=lambda x: {})

    def test_rejects_invalid_fencing_token(self):
        for token in (0, -1, True, 1.2):
            args = {**self.valid, "fencing_token": token}
            with self.subTest(token=token), self.assertRaisesRegex(ValueError, "FENCING_TOKEN"):
                self.receiver.apply(**args)

    def test_rejects_invalid_request_hash(self):
        with self.assertRaisesRegex(ValueError, "REQUEST_SHA256_INVALID"):
            self.receiver.apply(**{**self.valid, "request_sha256": "sha256:bad"})

    def test_requires_callable_effect(self):
        with self.assertRaisesRegex(ValueError, "DEPLOYMENT_APPLIER_REQUIRED"):
            self.receiver.apply(**{**self.valid, "apply_deployment": None})


if __name__ == "__main__":
    unittest.main()
