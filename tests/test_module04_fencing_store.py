import tempfile
import threading
import unittest
from pathlib import Path

from scripts.module_04_fencing_store import FencingStore


class FencingStoreTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.database = str(Path(self.tempdir.name) / "fencing.sqlite")
        self.store = FencingStore(self.database)

    def tearDown(self):
        self.tempdir.cleanup()

    def test_first_token_is_accepted_and_persisted(self):
        self.assertTrue(self.store.accept_fencing_token("payments/prod", 10, "uid-a"))
        self.assertEqual(self.store.highest_fencing_token("payments/prod"), 10)
        reopened = FencingStore(self.database)
        self.assertEqual(reopened.highest_fencing_token("payments/prod"), 10)

    def test_higher_token_fences_previous_request(self):
        self.assertTrue(self.store.accept_fencing_token("payments/prod", 10, "uid-a"))
        self.assertTrue(self.store.accept_fencing_token("payments/prod", 11, "uid-b"))
        self.assertFalse(self.store.accept_fencing_token("payments/prod", 10, "uid-a"))
        self.assertFalse(self.store.accept_fencing_token("payments/prod", 11, "uid-a"))
        self.assertTrue(self.store.accept_fencing_token("payments/prod", 11, "uid-b"))

    def test_equal_token_is_idempotent_only_for_same_uid(self):
        self.assertTrue(self.store.accept_fencing_token("payments/prod", 5, "uid-a"))
        self.assertTrue(self.store.accept_fencing_token("payments/prod", 5, "uid-a"))
        self.assertFalse(self.store.accept_fencing_token("payments/prod", 5, "uid-b"))

    def test_concurrent_equal_token_claim_has_one_uid_winner(self):
        barrier = threading.Barrier(8)
        results = []
        lock = threading.Lock()

        def claim(index):
            barrier.wait()
            result = FencingStore(self.database).accept_fencing_token(
                "payments/prod", 99, f"uid-{index}"
            )
            with lock:
                results.append((index, result))

        threads = [threading.Thread(target=claim, args=(i,)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(1 for _, accepted in results if accepted), 1)
        self.assertEqual(self.store.highest_fencing_token("payments/prod"), 99)

    def test_invalid_inputs_fail_closed(self):
        for resource, token, uid in [
            ("", 1, "uid"), ("r", 0, "uid"), ("r", True, "uid"), ("r", 1, "")
        ]:
            with self.subTest(resource=resource, token=token, uid=uid):
                with self.assertRaises(ValueError):
                    self.store.accept_fencing_token(resource, token, uid)

    def test_in_memory_database_is_rejected_as_non_durable(self):
        with self.assertRaisesRegex(ValueError, "DURABLE"):
            FencingStore(":memory:")


if __name__ == "__main__":
    unittest.main()
