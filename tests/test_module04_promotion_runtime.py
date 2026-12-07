import unittest
from threading import Event

from scripts.module_04_promotion_runtime import LeadershipLost, PromotionControllerRuntime
from scripts.module_04_promotion_controller import ResourceVersionConflict


class FakeReconciler:
    def __init__(self, conflicts=0):
        self.conflicts = conflicts
        self.calls = []

    def reconcile(self, namespace, name):
        self.calls.append((namespace, name))
        if self.conflicts:
            self.conflicts -= 1
            raise ResourceVersionConflict("409")
        return {"phase": "Applying"}


class FakeCustomObjects:
    def list_namespaced_custom_object(self, *args, **kwargs):
        return {"items": []}


class FakeWatcher:
    def __init__(self, events):
        self.events = events
        self.stopped = False
        self.call = None

    def stream(self, method, *args, **kwargs):
        self.call = (args, kwargs)
        return iter(self.events)

    def stop(self):
        self.stopped = True


class PromotionRuntimeTests(unittest.TestCase):
    def test_process_event_retries_resource_version_conflicts(self):
        reconciler = FakeReconciler(conflicts=2)
        delays = []
        runtime = PromotionControllerRuntime(
            reconciler, FakeCustomObjects(), sleep=delays.append,
            max_conflict_retries=3, base_backoff_seconds=0.1
        )
        result = runtime.process_event({
            "type": "MODIFIED",
            "object": {"metadata": {"name": "pr-1", "namespace": "supply-chain-system"}}
        })
        self.assertEqual(result["phase"], "Applying")
        self.assertEqual(len(reconciler.calls), 3)
        self.assertEqual(delays, [0.1, 0.2])

    def test_deleted_events_are_ignored(self):
        reconciler = FakeReconciler()
        runtime = PromotionControllerRuntime(reconciler, FakeCustomObjects())
        self.assertIsNone(runtime.process_event({
            "type": "DELETED", "object": {"metadata": {"name": "pr-1"}}
        }))
        self.assertEqual(reconciler.calls, [])

    def test_watch_updates_resource_version_and_stops_cleanly(self):
        stop = Event()
        watcher = FakeWatcher([
            {"type": "ADDED", "object": {"metadata": {
                "name": "pr-1", "namespace": "supply-chain-system", "resourceVersion": "rv-10"
            }}},
            {"type": "MODIFIED", "object": {"metadata": {
                "name": "pr-1", "namespace": "supply-chain-system", "resourceVersion": "rv-11"
            }}},
        ])
        reconciler = FakeReconciler()
        runtime = PromotionControllerRuntime(
            reconciler, FakeCustomObjects(), watch_factory=lambda: watcher
        )
        self.assertEqual(runtime.run_once(stop), 2)
        self.assertEqual(runtime.resource_version, "rv-11")
        self.assertEqual(len(reconciler.calls), 2)
        self.assertTrue(watcher.stopped)

    def test_conflict_retry_budget_is_bounded(self):
        runtime = PromotionControllerRuntime(
            FakeReconciler(conflicts=5), FakeCustomObjects(),
            sleep=lambda delay: None, max_conflict_retries=2
        )
        with self.assertRaises(ResourceVersionConflict):
            runtime.process_event({
                "type": "ADDED", "object": {"metadata": {"name": "pr-1"}}
            })

    def test_constructor_rejects_invalid_retry_policy(self):
        with self.assertRaises(ValueError):
            PromotionControllerRuntime(FakeReconciler(), FakeCustomObjects(),
                                       max_conflict_retries=0)


    def test_failed_reconcile_does_not_advance_watch_cursor(self):
        watcher = FakeWatcher([{
            "type": "MODIFIED",
            "object": {"metadata": {"name": "pr-1", "resourceVersion": "rv-10"}}
        }])
        runtime = PromotionControllerRuntime(
            FakeReconciler(conflicts=3), FakeCustomObjects(),
            watch_factory=lambda: watcher, sleep=lambda delay: None,
            max_conflict_retries=1
        )
        runtime.resource_version = "rv-9"
        with self.assertRaises(ResourceVersionConflict):
            runtime.run_once(Event())
        self.assertEqual(runtime.resource_version, "rv-9")

    def test_leadership_loss_blocks_reconciliation(self):
        reconciler = FakeReconciler()
        runtime = PromotionControllerRuntime(
            reconciler, FakeCustomObjects(), leadership_check=lambda: False
        )
        with self.assertRaises(LeadershipLost):
            runtime.process_event({
                "type": "MODIFIED",
                "object": {"metadata": {"name": "pr-1"}}
            })
        self.assertEqual(reconciler.calls, [])

    def test_leadership_is_rechecked_after_conflict_backoff(self):
        checks = iter([True, False])
        reconciler = FakeReconciler(conflicts=1)
        runtime = PromotionControllerRuntime(
            reconciler, FakeCustomObjects(),
            leadership_check=lambda: next(checks),
            sleep=lambda delay: None, max_conflict_retries=3
        )
        with self.assertRaises(LeadershipLost):
            runtime.process_event({
                "type": "MODIFIED",
                "object": {"metadata": {"name": "pr-1"}}
            })
        self.assertEqual(len(reconciler.calls), 1)

    def test_watch_cursor_is_not_advanced_after_leadership_loss(self):
        checks = iter([True, False])
        watcher = FakeWatcher([{
            "type": "MODIFIED",
            "object": {"metadata": {"name": "pr-1", "resourceVersion": "rv-10"}}
        }])
        runtime = PromotionControllerRuntime(
            FakeReconciler(), FakeCustomObjects(),
            watch_factory=lambda: watcher,
            leadership_check=lambda: next(checks)
        )
        runtime.resource_version = "rv-9"
        with self.assertRaises(LeadershipLost):
            runtime.run_once(Event())
        self.assertEqual(runtime.resource_version, "rv-9")
        self.assertTrue(watcher.stopped)

    def test_empty_watch_stream_uses_backoff_instead_of_busy_loop(self):
        stop = Event()
        watcher = FakeWatcher([])
        def stop_after_wait(delay):
            self.assertGreaterEqual(delay, 0)
            stop.set()
        runtime = PromotionControllerRuntime(
            FakeReconciler(), FakeCustomObjects(),
            watch_factory=lambda: watcher, sleep=stop_after_wait,
            base_backoff_seconds=0.1
        )
        runtime.run(stop)
        self.assertTrue(stop.is_set())


if __name__ == "__main__":
    unittest.main()
