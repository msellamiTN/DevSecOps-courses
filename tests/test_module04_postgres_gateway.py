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
