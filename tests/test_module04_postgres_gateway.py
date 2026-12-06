import unittest

from scripts.module_04_postgres_gateway import PostgresPromotionGateway


class PostgresGatewayValidationTests(unittest.TestCase):
    def setUp(self):
        self.gateway = PostgresPromotionGateway(lambda: self.fail("DB must not be opened"))
        self.request = {
            "artifact_digest": "sha256:" + "a" * 64,
            "environment": "staging",
        }

    def test_rejects_empty_resource_before_database_access(self):
        with self.assertRaisesRegex(ValueError, "RESOURCE_REQUIRED"):
            self.gateway.apply(resource="", idempotency_key="k",
                               fencing_token=1, request=self.request)

    def test_rejects_nonpositive_or_boolean_fencing_token(self):
        for token in (0, -1, True, 1.5):
            with self.subTest(token=token):
                with self.assertRaisesRegex(ValueError, "FENCING_TOKEN"):
                    self.gateway.apply(resource="svc/prod", idempotency_key="k",
                                       fencing_token=token, request=self.request)

    def test_rejects_non_sha256_artifact_digest(self):
        invalid = {**self.request, "artifact_digest": "sha256:BAD"}
        with self.assertRaisesRegex(ValueError, "ARTIFACT_DIGEST_INVALID"):
            self.gateway.apply(resource="svc/prod", idempotency_key="k",
                               fencing_token=1, request=invalid)

    def test_rejects_missing_environment(self):
        invalid = {"artifact_digest": "sha256:" + "b" * 64}
        with self.assertRaisesRegex(ValueError, "ENVIRONMENT_REQUIRED"):
            self.gateway.apply(resource="svc/prod", idempotency_key="k",
                               fencing_token=1, request=invalid)

    def test_rejects_non_object_request(self):
        with self.assertRaisesRegex(ValueError, "REQUEST_MUST_BE_OBJECT"):
            self.gateway.apply(resource="svc/prod", idempotency_key="k",
                               fencing_token=1, request=[])

    def test_requires_callable_connection_factory(self):
        with self.assertRaisesRegex(ValueError, "CONNECTION_FACTORY_REQUIRED"):
            PostgresPromotionGateway(None)


if __name__ == "__main__":
    unittest.main()

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    import psycopg
except ImportError:
    psycopg = None


@unittest.skipUnless(os.getenv("DATA2AI_POSTGRES_TEST_DSN") and psycopg,
                     "PostgreSQL integration DSN/psycopg not configured")
class PostgresGatewayIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dsn = os.environ["DATA2AI_POSTGRES_TEST_DSN"]
        cls.schema_sql = (Path(__file__).parents[1] /
                          "infra/postgres/module-04-promotion-gateway/001_schema.sql").read_text()
        with psycopg.connect(cls.dsn) as db:
            db.execute(cls.schema_sql)
            migration_002 = (Path(__file__).parents[1] /
                             "infra/postgres/module-04-promotion-gateway/002_effect_receipts.sql").read_text()
            db.execute(migration_002)
            db.execute("TRUNCATE promotion_effects, promotion_outbox, promotion_operations, promotion_fencing")

    def setUp(self):
        self.gateway = PostgresPromotionGateway(lambda: psycopg.connect(self.dsn))
        self.request = {
            "artifact_digest": "sha256:" + "d" * 64,
            "environment": "staging",
            "manifest": {"replicas": 2},
        }

    def test_concurrent_equal_token_has_exactly_one_commit(self):
        barrier = threading.Barrier(8)

        def apply(index):
            barrier.wait()
            try:
                return self.gateway.apply(
                    resource="integration/concurrent",
                    idempotency_key=f"parallel-{index}",
                    fencing_token=17,
                    request=self.request,
                )["state"]
            except RuntimeError as exc:
                return str(exc)

        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(apply, range(8)))
        self.assertEqual(outcomes.count("ACCEPTED"), 1)
        self.assertEqual(outcomes.count("STALE_FENCING_TOKEN"), 7)
        self.assertEqual(self.gateway.highest_fencing_token("integration/concurrent"), 17)
        self.assertEqual(len(self.gateway.pending_outbox()), 1)

    def test_exact_replay_and_stale_token_rejection(self):
        first = self.gateway.apply(
            resource="integration/replay", idempotency_key="once",
            fencing_token=3, request=self.request
        )
        replay = self.gateway.apply(
            resource="integration/replay", idempotency_key="once",
            fencing_token=3, request=self.request
        )
        self.assertFalse(first["replayed"])
        self.assertTrue(replay["replayed"])
        with self.assertRaisesRegex(RuntimeError, "STALE_FENCING_TOKEN"):
            self.gateway.apply(
                resource="integration/replay", idempotency_key="stale",
                fencing_token=2, request=self.request
            )
