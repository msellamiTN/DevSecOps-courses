import copy
import unittest

from scripts.module_04_promotion_controller import (
    PromotionReconciler, ResourceVersionConflict, request_sha256,
)


def make_request(token=1, uid="uid-001", replicas=2):
    spec = {
        "resource": "securebank/staging",
        "idempotencyKey": "deploy-001",
        "fencingToken": token,
        "artifactDigest": "sha256:" + "a" * 64,
        "image": "registry.example/securebank@" + "sha256:" + "a" * 64,
        "environment": "staging",
        "replicas": replicas,
    }
    spec["requestSha256"] = request_sha256(spec)
    return {"apiVersion": "supplychain.data2ai.io/v1alpha1",
            "kind": "PromotionRequest",
            "metadata": {"name": "deploy-001", "namespace": "supply-chain-system",
                         "uid": uid, "generation": 1, "resourceVersion": "10"},
            "spec": spec}


class FakeClient:
    def __init__(self, request):
        self.request = copy.deepcopy(request)
        self.deployment = None
        self.highest = {}
        self.accepted_uid = {}
        self.events = {}
        self.status_writes = []
        self.conflict_status = False

    def get_request(self, namespace, name):
        return copy.deepcopy(self.request)

    def get_deployment(self, namespace, name):
        return copy.deepcopy(self.deployment)

    def apply_deployment(self, namespace, manifest, resource_version):
        self.deployment = copy.deepcopy(manifest)
        self.deployment["metadata"].update({"resourceVersion": "21", "generation": 3})
        self.deployment["status"] = {}
        return copy.deepcopy(self.deployment)

    def update_status(self, namespace, name, resource_version, status):
        if self.conflict_status:
            raise ResourceVersionConflict("409 Conflict")
        self.status_writes.append((resource_version, copy.deepcopy(status)))
        self.request["metadata"]["resourceVersion"] = str(int(resource_version) + 1)
        self.request["status"] = copy.deepcopy(status)
        return copy.deepcopy(status)

    def highest_fencing_token(self, resource):
        return self.highest.get(resource, 0)

    def accept_fencing_token(self, resource, token, request_uid):
        current = self.highest.get(resource, 0)
        if token < current:
            return False
        if token == current and self.accepted_uid.get(resource) != request_uid:
            return False
        self.highest[resource] = token
        self.accepted_uid[resource] = request_uid
        return True

    def publish_event_once(self, event_key, event):
        self.events.setdefault(event_key, copy.deepcopy(event))


class PromotionControllerTests(unittest.TestCase):
    def setUp(self):
        self.request = make_request()
        self.client = FakeClient(self.request)
        self.reconciler = PromotionReconciler(self.client, lambda request: None)

    def test_first_reconcile_applies_pinned_deployment_and_reports_applying(self):
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Applying")
        annotations = self.client.deployment["metadata"]["annotations"]
        self.assertEqual(annotations["supplychain.data2ai.io/promotion-request-uid"], "uid-001")
        self.assertEqual(annotations["supplychain.data2ai.io/fencing-token"], "1")
        self.assertTrue(self.client.deployment["spec"]["template"]["spec"]["containers"][0]["image"].endswith("a" * 64))

    def test_second_reconcile_observes_ready_rollout_and_marks_applied(self):
        self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.client.deployment["status"] = {
            "observedGeneration": 3, "updatedReplicas": 2,
            "availableReplicas": 2, "readyReplicas": 2,
        }
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Applied")
        self.assertIn("uid-001:1:promotion.applied", self.client.events)
        writes_after_applied = len(self.client.status_writes)
        stable = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(stable["phase"], "Applied")
        self.assertEqual(len(self.client.status_writes), writes_after_applied)
        self.assertEqual(len(self.client.events), 2)

    def test_duplicate_reconcile_does_not_reapply_same_deployment(self):
        self.reconciler.reconcile("supply-chain-system", "deploy-001")
        first = copy.deepcopy(self.client.deployment)
        self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(self.client.deployment, first)

    def test_stale_fencing_token_is_rejected(self):
        self.client.highest["securebank/staging"] = 4
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Rejected")
        self.assertEqual(status["conditions"][0]["reason"], "PROMOTION_STALE_FENCING_TOKEN")
        self.assertIsNone(self.client.deployment)

    def test_same_fencing_token_cannot_be_replayed_by_another_request_uid(self):
        self.client.highest["securebank/staging"] = 1
        self.client.accepted_uid["securebank/staging"] = "different-uid"
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Rejected")
        self.assertEqual(status["conditions"][0]["reason"], "PROMOTION_FENCING_TOKEN_REPLAY")

    def test_provenance_or_authorization_failure_fails_closed(self):
        reconciler = PromotionReconciler(self.client, lambda request: (_ for _ in ()).throw(PermissionError("TRUST_POLICY_DENIED")))
        status = reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Rejected")
        self.assertIsNone(self.client.deployment)

    def test_request_digest_tampering_is_rejected(self):
        self.client.request["spec"]["replicas"] = 9
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Rejected")
        self.assertEqual(status["conditions"][0]["reason"], "PROMOTION_REQUEST_DIGEST_MISMATCH")

    def test_image_must_match_artifact_digest(self):
        self.client.request["spec"]["image"] = "registry.example/securebank@sha256:" + "b" * 64
        self.client.request["spec"]["requestSha256"] = request_sha256(self.client.request["spec"])
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Rejected")
        self.assertEqual(status["conditions"][0]["reason"], "PROMOTION_IMAGE_NOT_PINNED_TO_ARTIFACT")

    def test_resource_version_conflict_is_propagated_for_requeue(self):
        self.client.conflict_status = True
        with self.assertRaises(ResourceVersionConflict):
            self.reconciler.reconcile("supply-chain-system", "deploy-001")

    def test_event_publication_is_deduplicated_by_uid_and_generation(self):
        self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(len(self.client.events), 1)


    def test_rejection_status_omits_null_fields_and_has_crd_transition_time(self):
        self.client.highest["securebank/staging"] = 3
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Rejected")
        self.assertNotIn("acceptedFencingToken", status)
        self.assertEqual(status["observedRequestSha256"], self.request["spec"]["requestSha256"])
        condition = status["conditions"][0]
        self.assertIn("lastTransitionTime", condition)
        self.assertTrue(condition["lastTransitionTime"].endswith("Z"))

    def test_malformed_spec_produces_schema_safe_rejection_status(self):
        del self.client.request["spec"]["requestSha256"]
        status = self.reconciler.reconcile("supply-chain-system", "deploy-001")
        self.assertEqual(status["phase"], "Rejected")
        self.assertNotIn("observedRequestSha256", status)
        self.assertNotIn("acceptedFencingToken", status)
        self.assertIn("lastTransitionTime", status["conditions"][0])


if __name__ == "__main__":
    unittest.main()
