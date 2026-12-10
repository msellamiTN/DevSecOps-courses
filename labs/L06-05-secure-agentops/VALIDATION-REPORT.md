# L06-05 Validation Report

**Validation date:** 10 December 2026

## Executed checks

| Check | Result | Notes |
|---|---|---|
| Python source compilation | PASS | `python -m compileall -q agent validation` |
| Required-file and runtime-hardening checks | PASS | `python validation/verify.py` — 26 required files |
| Unit/security/integration tests | PASS | 33 tests passed (incl. Vault provider, GitLab tool, LLM planner, durable store, TEI reranker) |
| API smoke tests | PASS | Health, authentication, read operation, prompt-injection denial, approval separation, simulation and replay denial |
| YAML parsing | PASS | Agent manifest, policy, attack fixtures, Semgrep rules, Compose, OTel Collector, Prometheus, Tempo and Grafana datasource files |
| Live Compose deployment | PASS | Executed 2026-12-10 on the course VM — see `../../docs/real-environment-validation.md` and `docs/deployment-guide.md` |

## Test coverage summary

- Valid read-only tool operation.
- Unlisted `secrets.read` proposal denied by policy gateway.
- Unknown identity denied.
- Unknown arguments and invalid transaction parameters denied.
- Analyst cannot approve their own transaction.
- Supervisor approval bound to the exact requester, tool and arguments.
- Approval is single-use; replay denied.
- Transaction response explicitly marked `SIMULATED_ONLY` with `external_side_effect=false`.
- Prometheus metrics endpoint available.
- Vault KV provider resolves secrets and falls back to env.
- `gitlab.pipeline_status` uses the Vault-held PAT and fails closed without it.
- `LLMPlanner` parses OpenAI-compatible responses and fails closed on errors/garbage.
- `SqliteApprovalStore` + run memory persist across restart.
- TEI reranker re-orders memory context and fails open when unavailable.

## Executed live on the course VM (2026-12-10)

- Full `docker compose up -d --build` on the `pipeline` VM: `agent-api` healthy, Vault + `vault-init` seeding, `llm` (llama.cpp + unsloth Qwen3-0.6B GGUF), `ranker` (TEI bge-reranker-base), Tempo, Prometheus, Grafana.
- Sovereign LLM run: `AGENT_PLANNER=llm` — Qwen3-0.6B proposed `balance.read`, gateway allowed, tool executed. Zero external API calls.
- Direct probes: `/rerank` → 200 with scores; `/v1/models` on `:8799`.
- Approval durability: pending approval issued pre-restart still approved post-restart (`SqliteApprovalStore`).
- Observability: `agent_*` metrics counted; traces reached Tempo via the OTel collector.
- Fixes applied live: internal-network port publishing, host port collisions, OTel contrib tag, Tempo 3.x config, OTLP receiver endpoints, `LLM_TIMEOUT_SECONDS` default.

## Not executed in this environment

- Jenkins Pipeline execution of `ci/Jenkinsfile.agentops`: requires a configured Jenkins agent with Docker access and the listed scanner images.
- Cosign manifest signing: optional stage; requires the Jenkins Secret-file credential, matching public key and Cosign CLI on the agent.

The passing tests and the recorded VM run establish application-level and deployment behavior for this lab. They do not constitute a production security certification.
