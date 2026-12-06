import unittest
from datetime import datetime, timedelta, timezone

from scripts.module_04_leader_election import KubernetesLeaseCoordinator


class ApiError(Exception):
    def __init__(self, status):
        self.status = status


class FakeApi:
    def __init__(self):
        self.lease = None
        self.rv = 0

    def read_namespaced_lease(self, name, namespace):
        if self.lease is None:
            raise ApiError(404)
        return self.lease

    def create_namespaced_lease(self, namespace, body):
        if self.lease is not None:
            raise ApiError(409)
        self.rv += 1
        self.lease = {"metadata": {"name": body["metadata"]["name"],
                                   "resourceVersion": str(self.rv)},
                      "spec": dict(body["spec"])}
        return self.lease

    def replace_namespaced_lease(self, name, namespace, body):
        if self.lease is None or body["metadata"]["resourceVersion"] != self.lease["metadata"]["resourceVersion"]:
            raise ApiError(409)
        self.rv += 1
        self.lease = {"metadata": {"name": name, "resourceVersion": str(self.rv)},
                      "spec": dict(body["spec"])}
        return self.lease


class LeaseElectionTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
        self.api = FakeApi()

    def coordinator(self, identity):
        return KubernetesLeaseCoordinator(
            self.api, "supply-chain-system", "promotion-controller",
            identity, lease_duration_seconds=15, clock=lambda: self.now
        )

    def test_first_controller_creates_and_acquires_lease(self):
        c = self.coordinator("controller-a")
        self.assertTrue(c.acquire_or_renew())
        self.assertTrue(c.leadership.is_leader)
        self.assertEqual(self.api.lease["spec"]["holderIdentity"], "controller-a")

    def test_live_lease_excludes_second_controller(self):
        a, b = self.coordinator("controller-a"), self.coordinator("controller-b")
        self.assertTrue(a.acquire_or_renew())
        self.assertFalse(b.acquire_or_renew())
        self.assertFalse(b.leadership.is_leader)

    def test_holder_renews_with_resource_version_cas(self):
        c = self.coordinator("controller-a")
        self.assertTrue(c.acquire_or_renew())
        first_rv = c.leadership.resource_version
        self.now += timedelta(seconds=5)
        self.assertTrue(c.acquire_or_renew())
        self.assertNotEqual(c.leadership.resource_version, first_rv)

    def test_expired_lease_can_be_taken_over_and_increments_transitions(self):
        a, b = self.coordinator("controller-a"), self.coordinator("controller-b")
        self.assertTrue(a.acquire_or_renew())
        self.now += timedelta(seconds=16)
        self.assertTrue(b.acquire_or_renew())
        self.assertEqual(self.api.lease["spec"]["holderIdentity"], "controller-b")
        self.assertEqual(b.leadership.lease_transitions, 1)

    def test_release_only_releases_current_holder(self):
        a, b = self.coordinator("controller-a"), self.coordinator("controller-b")
        self.assertTrue(a.acquire_or_renew())
        self.assertFalse(b.release())
        self.assertTrue(a.release())
        self.assertIsNone(self.api.lease["spec"]["holderIdentity"])

    def test_conflict_fails_closed(self):
        class ConflictApi(FakeApi):
            def create_namespaced_lease(self, namespace, body):
                raise ApiError(409)
        c = KubernetesLeaseCoordinator(ConflictApi(), "ns", "lease", "a",
                                       clock=lambda: self.now)
        self.assertFalse(c.acquire_or_renew())
        self.assertFalse(c.leadership.is_leader)

    def test_invalid_duration_rejected(self):
        with self.assertRaises(ValueError):
            KubernetesLeaseCoordinator(self.api, "ns", "lease", "a", 2)


if __name__ == "__main__":
    unittest.main()
