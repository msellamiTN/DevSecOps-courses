import unittest

from scripts.module_04_kubernetes_adapter import KubernetesPromotionClient
from scripts.module_04_promotion_controller import ResourceVersionConflict


class ApiError(Exception):
    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status = status


class FakeCustomObjects:
    def __init__(self):
        self.status_body = None

    def get_namespaced_custom_object(self, *args):
        return {"metadata": {"name": args[-1]}}

    def patch_namespaced_custom_object_status(self, *args):
        self.status_body = args[-1]
        return self.status_body


class FakeApps:
    api_client = None

    def __init__(self):
        self.created = None
        self.patched = None
        self.read_error = None

    def read_namespaced_deployment(self, name, namespace):
        if self.read_error:
            raise self.read_error
        return {"metadata": {"name": name, "namespace": namespace}}

    def create_namespaced_deployment(self, namespace, body):
        self.created = (namespace, body)
        return body

    def patch_namespaced_deployment(self, name, namespace, body):
        self.patched = (name, namespace, body)
        return body


class FakeCore:
    def __init__(self):
        self.events = []
        self.error = None

    def create_namespaced_event(self, namespace, body):
        if self.error:
            raise self.error
        self.events.append((namespace, body))


class FakeFencing:
    def highest_fencing_token(self, resource):
        return 17

    def accept_fencing_token(self, resource, token, uid):
        return token >= 17


class KubernetesAdapterTests(unittest.TestCase):
    def setUp(self):
        self.custom = FakeCustomObjects()
        self.apps = FakeApps()
        self.core = FakeCore()
        self.adapter = KubernetesPromotionClient(
            self.custom, self.apps, self.core, FakeFencing()
        )

    def test_missing_deployment_returns_none(self):
        self.apps.read_error = ApiError(404)
        self.assertIsNone(self.adapter.get_deployment("supply-chain-system", "api"))

    def test_other_read_errors_are_not_hidden(self):
        self.apps.read_error = ApiError(403)
        with self.assertRaises(ApiError):
            self.adapter.get_deployment("supply-chain-system", "api")

    def test_create_deployment_when_resource_does_not_exist(self):
        manifest = {"metadata": {"name": "api"}, "spec": {}}
        result = self.adapter.apply_deployment("supply-chain-system", manifest, None)
        self.assertEqual(result, manifest)
        self.assertEqual(self.apps.created[0], "supply-chain-system")

    def test_patch_deployment_uses_resource_version(self):
        manifest = {"metadata": {"name": "api"}, "spec": {}}
        self.adapter.apply_deployment("supply-chain-system", manifest, "rv-9")
        self.assertEqual(self.apps.patched[2]["metadata"]["resourceVersion"], "rv-9")

    def test_deployment_conflict_is_translated_for_requeue(self):
        class ConflictApps(FakeApps):
            def patch_namespaced_deployment(self, *args):
                raise ApiError(409)
        adapter = KubernetesPromotionClient(self.custom, ConflictApps(), self.core, FakeFencing())
        with self.assertRaises(ResourceVersionConflict):
            adapter.apply_deployment("supply-chain-system", {"metadata": {"name": "api"}}, "rv-1")

    def test_status_patch_carries_resource_version(self):
        status = {"phase": "Applying"}
        self.adapter.update_status("supply-chain-system", "pr-1", "rv-12", status)
        self.assertEqual(self.custom.status_body["metadata"]["resourceVersion"], "rv-12")
        self.assertEqual(self.custom.status_body["status"], status)

    def test_status_conflict_is_translated_for_requeue(self):
        class ConflictCustom(FakeCustomObjects):
            def patch_namespaced_custom_object_status(self, *args):
                raise ApiError(409)
        adapter = KubernetesPromotionClient(ConflictCustom(), self.apps, self.core, FakeFencing())
        with self.assertRaises(ResourceVersionConflict):
            adapter.update_status("supply-chain-system", "pr-1", "rv-1", {"phase": "Applying"})

    def test_event_name_is_deterministic_and_duplicate_is_ignored(self):
        event = {"requestUID": "uid-1", "requestName": "pr-1",
                 "namespace": "supply-chain-system", "reason": "PromotionApplied",
                 "resource": "api/staging", "generation": 2, "type": "Normal"}
        self.adapter.publish_event_once("uid-1:2:applied", event)
        name = self.core.events[0][1]["metadata"]["name"]
        self.core.error = ApiError(409)
        self.adapter.publish_event_once("uid-1:2:applied", event)
        self.assertEqual(name, self.core.events[0][1]["metadata"]["name"])
        self.assertEqual(len(self.core.events), 1)

    def test_fencing_store_is_delegated(self):
        self.assertEqual(self.adapter.highest_fencing_token("api/staging"), 17)
        self.assertTrue(self.adapter.accept_fencing_token("api/staging", 17, "uid-1"))


if __name__ == "__main__":
    unittest.main()
