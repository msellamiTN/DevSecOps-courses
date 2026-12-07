import unittest

from scripts.module_04_kubernetes_deployment_applier import KubernetesDeploymentEffectApplier
from scripts.module_04_promotion_controller import ResourceVersionConflict


class ApiError(Exception):
    def __init__(self, status=None, message="API error"):
        super().__init__(message)
        self.status = status


def manifest(token=7, key="once", image_digest="a"):
    digest = "sha256:" + image_digest * 64
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            "name": "securebank",
            "annotations": {
                "supplychain.data2ai.io/promotion-request-uid": "uid-1",
                "supplychain.data2ai.io/resource": "securebank/staging",
                "supplychain.data2ai.io/idempotency-key": key,
                "supplychain.data2ai.io/request-sha256": "sha256:" + "b" * 64,
                "supplychain.data2ai.io/fencing-token": str(token),
                "supplychain.data2ai.io/artifact-digest": digest,
            },
        },
        "spec": {
            "replicas": 2,
            "template": {"spec": {"containers": [
                {"name": "app", "image": "registry.invalid/app@" + digest}
            ]}},
        },
    }


class FakeApps:
    def __init__(self):
        self.live = None
        self.create_error = None
        self.patch_error = None
        self.created = 0
        self.patched = 0

    def read_namespaced_deployment(self, name, namespace):
        if self.live is None:
            raise ApiError(404)
        return self.live

    def create_namespaced_deployment(self, namespace, body):
        self.created += 1
        if self.create_error:
            error, commit_first = self.create_error
            if commit_first:
                self.live = {**body, "metadata": {**body["metadata"], "resourceVersion": "2"}}
            raise error
        self.live = {**body, "metadata": {**body["metadata"], "resourceVersion": "1"}}
        return self.live

    def patch_namespaced_deployment(self, name, namespace, body):
        self.patched += 1
        if self.patch_error:
            error, commit_first = self.patch_error
            if commit_first:
                self.live = {**body, "metadata": {**body["metadata"], "resourceVersion": "3"}}
            raise error
        self.live = {**body, "metadata": {**body["metadata"], "resourceVersion": "3"}}
        return self.live


class KubernetesDeploymentApplierTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeApps()
        self.applier = KubernetesDeploymentEffectApplier(self.api)

    def test_create_pinned_deployment_with_fence_annotations(self):
        result = self.applier(manifest())
        self.assertEqual(result["metadata"]["namespace"], "supply-chain-system")
        self.assertEqual(self.api.created, 1)

    def test_exact_replay_returns_live_deployment_without_second_write(self):
        self.applier(manifest())
        result = self.applier(manifest())
        self.assertEqual(result["metadata"]["resourceVersion"], "1")
        self.assertEqual(self.api.created, 1)

    def test_newer_live_token_rejects_stale_effect(self):
        self.applier(manifest(token=8))
        with self.assertRaisesRegex(RuntimeError, "NEWER_FENCING"):
            self.applier(manifest(token=7))

    def test_equal_token_different_effect_is_rejected(self):
        self.applier(manifest())
        with self.assertRaisesRegex(RuntimeError, "TOKEN_REUSED"):
            self.applier(manifest(key="different"))

    def test_higher_token_patches_with_resource_version(self):
        self.applier(manifest(token=7))
        self.applier(manifest(token=8))
        self.assertEqual(self.api.patched, 1)
        self.assertEqual(self.api.live["metadata"]["resourceVersion"], "3")

    def test_create_timeout_after_commit_recovers_by_read(self):
        self.api.create_error = (ApiError(None, "connection reset"), True)
        result = self.applier(manifest())
        self.assertEqual(result["metadata"]["resourceVersion"], "2")

    def test_patch_timeout_after_commit_recovers_by_read(self):
        self.applier(manifest(token=7))
        self.api.patch_error = (ApiError(None, "read timeout"), True)
        result = self.applier(manifest(token=8))
        self.assertEqual(result["metadata"]["resourceVersion"], "3")

    def test_conflict_without_matching_effect_is_requeued(self):
        self.api.create_error = (ApiError(409), False)
        with self.assertRaises(ResourceVersionConflict):
            self.applier(manifest())

    def test_missing_fencing_annotations_fail_closed(self):
        bad = manifest()
        del bad["metadata"]["annotations"]["supplychain.data2ai.io/fencing-token"]
        with self.assertRaisesRegex(ValueError, "ANNOTATIONS_MISSING"):
            self.applier(bad)

    def test_tagged_or_unpinned_images_are_rejected(self):
        bad = manifest()
        bad["spec"]["template"]["spec"]["containers"][0]["image"] = "registry.invalid/app:latest"
        with self.assertRaisesRegex(ValueError, "DIGEST_IMAGES"):
            self.applier(bad)

    def test_artifact_digest_must_match_an_image(self):
        bad = manifest()
        bad["metadata"]["annotations"]["supplychain.data2ai.io/artifact-digest"] = "sha256:" + "c" * 64
        with self.assertRaisesRegex(ValueError, "NOT_BOUND"):
            self.applier(bad)


if __name__ == "__main__":
    unittest.main()
