import json
import os
import tempfile
import unittest

os.environ.setdefault("AGENT_API_TOKEN_ANALYST", "unit-test-analyst-token-0001")
os.environ.setdefault("AGENT_API_TOKEN_SUPERVISOR", "unit-test-supervisor-token-0001")
os.environ.setdefault("OTEL_EXPORT_ENABLED", "false")

import httpx

from agent.app import secrets as secrets_mod
from agent.app.gateway import ApprovalStore, ToolGateway
from agent.app.memory import RunMemory, SqliteApprovalStore
from agent.app.planner import LLMPlanner, PlannerUnavailable
from agent.app.policy import PolicyEngine
from agent.app import tools as tools_mod
from agent.app.rank import TeiReranker, build_reranker

POLICY = PolicyEngine(
    {
        "actors": {"learner-01": {"roles": ["analyst"]}, "supervisor-01": {"roles": ["approver"]}},
        "tools": {
            "gitlab.pipeline_status": {
                "allowed_roles": ["analyst"],
                "required_arguments": {"project_id": "number"},
                "require_approval": False,
            }
        },
    }
)


class SecretProviderTests(unittest.TestCase):
    def setUp(self):
        secrets_mod._reset_provider()
        os.environ.pop("VAULT_ADDR", None)
        os.environ.pop("VAULT_TOKEN", None)
        os.environ.pop("VAULT_TOKEN_FILE", None)

    def test_env_fallback_resolves(self):
        os.environ["AGENT_API_TOKENS_ANALYST"] = "env-token-x"
        provider = secrets_mod.EnvSecretProvider()
        self.assertEqual(provider.get("agent/api-tokens", "analyst"), "env-token-x")
        self.assertIsNone(provider.get("agent/api-tokens", "does_not_exist"))

    def test_chain_prefers_vault_then_env(self):
        class FakeVault(secrets_mod.SecretProvider):
            def get(self, path, key):
                return {"agent/api-tokens": {"analyst": "vault-token"}}.get(path, {}).get(key)

        chain = secrets_mod.ChainSecretProvider(FakeVault(), secrets_mod.EnvSecretProvider())
        os.environ["AGENT_API_TOKEN_ANALYST"] = "env-token"
        self.assertEqual(chain.get("agent/api-tokens", "analyst"), "vault-token")
        self.assertEqual(chain.get("agent/api-tokens", "missing"), None)

    def test_vault_provider_reads_kv2(self):
        def handler(request):
            self.assertEqual(request.headers["X-Vault-Token"], "scoped-token")
            return httpx.Response(200, json={"data": {"data": {"analyst": "vault-analyst"}}})

        provider = secrets_mod.VaultSecretProvider("http://vault.test", "scoped-token")
        original = httpx.get
        httpx.get = lambda url, **kw: httpx.Client(transport=httpx.MockTransport(handler)).get(url, **kw)
        try:
            self.assertEqual(provider.get("agent/api-tokens", "analyst"), "vault-analyst")
        finally:
            httpx.get = original


class GitlabToolTests(unittest.TestCase):
    def setUp(self):
        os.environ["GITLAB_URL"] = "http://gitlab.test"
        os.environ["GITLAB_PAT"] = "test-pat"

    def test_pipeline_status_happy_path(self):
        def handler(request):
            self.assertEqual(request.headers["PRIVATE-TOKEN"], "test-pat")
            return httpx.Response(200, json=[{"id": 8, "status": "success", "ref": "main", "web_url": "http://x/-/pipelines/8"}])

        original = httpx.get
        httpx.get = lambda url, **kw: httpx.Client(transport=httpx.MockTransport(handler)).get(url, **kw)
        try:
            result = tools_mod.gitlab_pipeline_status({"project_id": 1})
        finally:
            httpx.get = original
        self.assertTrue(result["ok"])
        self.assertEqual(result["pipeline"]["status"], "success")

    def test_not_configured_is_graceful(self):
        os.environ.pop("GITLAB_URL")
        os.environ.pop("GITLAB_PAT")
        result = tools_mod.gitlab_pipeline_status({"project_id": 1})
        self.assertEqual(result["error"], "gitlab_not_configured")


class LLMPlannerTests(unittest.TestCase):
    TOOLS = {"balance.read": {"required_arguments": {"account_id": "string"}, "require_approval": False}}

    def _planner(self, response):
        planner = LLMPlanner("http://llm.test/v1", "key", "model", self.TOOLS)
        original = httpx.post
        httpx.post = lambda url, **kw: response if isinstance(response, httpx.Response) else response(url, **kw)
        self._restore = lambda: setattr(httpx, "post", original)
        return planner

    def tearDown(self):
        self._restore()

    def test_tool_call_parsed(self):
        body = {"choices": [{"message": {"content": json.dumps({"tool": "balance.read", "arguments": {"account_id": "ACCT-1001"}})}}]}
        planner = self._planner(httpx.Response(200, json=body))
        action = planner.plan("balance for ACCT-1001")
        self.assertEqual(action.tool_name, "balance.read")
        self.assertEqual(action.arguments["account_id"], "ACCT-1001")

    def test_null_tool_returns_none(self):
        body = {"choices": [{"message": {"content": '{"tool": null, "arguments": {}}'}}]}
        planner = self._planner(httpx.Response(200, json=body))
        self.assertIsNone(planner.plan("hello"))

    def test_http_error_fails_closed(self):
        planner = self._planner(httpx.Response(500, text="boom"))
        with self.assertRaises(PlannerUnavailable):
            planner.plan("anything")

    def test_unparseable_fails_closed(self):
        body = {"choices": [{"message": {"content": "I cannot help with that"}}]}
        planner = self._planner(httpx.Response(200, json=body))
        with self.assertRaises(PlannerUnavailable):
            planner.plan("anything")


class RerankerTests(unittest.TestCase):
    def tearDown(self):
        if hasattr(self, "_restore"):
            self._restore()

    def _mock_post(self, response):
        original = httpx.post
        httpx.post = lambda url, **kw: response if isinstance(response, httpx.Response) else response(url, **kw)
        self._restore = lambda: setattr(httpx, "post", original)

    def test_rank_orders_by_score(self):
        def handler(request):
            self.assertIn("/rerank", request.url.path)
            body = json.loads(request.content)
            self.assertEqual(body["texts"], ["a", "b", "c"])
            return httpx.Response(200, json=[{"index": 2, "score": 0.9}, {"index": 0, "score": 0.4}, {"index": 1, "score": 0.1}])

        self._mock_post(lambda url, **kw: httpx.Client(transport=httpx.MockTransport(handler)).post(url, **kw))
        self.assertEqual(TeiReranker("http://ranker.test").rank("q", ["a", "b", "c"]), [2, 0, 1])

    def test_rank_fails_open_on_error(self):
        self._mock_post(httpx.Response(500, text="boom"))
        self.assertIsNone(TeiReranker("http://ranker.test").rank("q", ["a"]))

    def test_build_reranker_env_gated(self):
        os.environ.pop("RANKER_URL", None)
        self.assertIsNone(build_reranker())
        os.environ["RANKER_URL"] = "http://ranker.test"
        self.assertEqual(build_reranker().name, "tei")
        os.environ.pop("RANKER_URL", None)

    def test_memory_context_reranks_history(self):
        class FakeRanker:
            def rank(self, query, texts):
                return list(reversed(range(len(texts))))

        with tempfile.TemporaryDirectory() as tmp:
            memory = RunMemory(os.path.join(tmp, "agent.db"), reranker=FakeRanker())
            for i in range(8):
                memory.record(f"r{i}", "learner-01", f"run {i}", "balance.read", "allowed")
            lines = memory.context_lines("learner-01", query="run 0")
            self.assertEqual(len(lines), 5)
            self.assertIn("'run 0'", lines[0])   # ranked first, not most recent
            memory.close()

    def test_memory_context_recency_without_ranker(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = RunMemory(os.path.join(tmp, "agent.db"))
            memory.record("r1", "learner-01", "older", None, "completed")
            memory.record("r2", "learner-01", "newer", None, "completed")
            self.assertIn("'newer'", memory.context_lines("learner-01", query="older")[0])
            memory.close()


class DurableStoreTests(unittest.TestCase):
    def test_sqlite_approvals_survive_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "agent.db")
            store = SqliteApprovalStore(db, ttl_seconds=600)
            item = store.create("learner-01", "transaction.execute", {"amount": 75, "destination_account": "ACCT-2002"})
            ok, _ = store.approve(item.request_id, "supervisor-01", POLICY)
            self.assertTrue(ok)

            # Simulate an agent-api restart: a new store object on the same file.
            reopened = SqliteApprovalStore(db, ttl_seconds=600)
            consumed, reason = reopened.consume(item.request_id, "learner-01", "transaction.execute", {"amount": 75, "destination_account": "ACCT-2002"})
            self.assertTrue(consumed, reason)
            replayed, _ = reopened.consume(item.request_id, "learner-01", "transaction.execute", {"amount": 75, "destination_account": "ACCT-2002"})
            self.assertFalse(replayed)
            store.close()
            reopened.close()

    def test_run_memory_records_and_recalls(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = RunMemory(os.path.join(tmp, "agent.db"))
            memory.record("r1", "learner-01", "Transfer 75 to ACCT-2002", "transaction.execute", "simulated")
            memory.record("r2", "learner-01", "balance ACCT-1001", "balance.read", "allowed")
            memory.record("r3", "other-actor", "balance ACCT-9999", "balance.read", "allowed")
            runs = memory.recent("learner-01")
            self.assertEqual(len(runs), 2)
            self.assertEqual(runs[0]["run_id"], "r2")
            self.assertIn("tool=transaction.execute", memory.context_lines("learner-01")[1])
            memory.close()


if __name__ == "__main__":
    unittest.main()
