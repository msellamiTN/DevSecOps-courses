# Deployment Guide — L06-05 Secure AgentOps

End-to-end deployment reference for the full sovereign agent stack: Vault, agent-api, local LLM (llama.cpp + unsloth GGUF), TEI reranker, durable memory, and the observability chain (OTel collector, Tempo, Prometheus, Grafana). Everything on this page was executed and verified on the course VM (`WS-WIN11-HYPERV-VAGRANT`, `pipeline`); see `../../docs/real-environment-validation.md` for the evidence record.

## 1. Architecture

```
                        ┌────────────────────────── agentops (internal) ──────────────────────────┐
 learner → :8085 ──►   agent-api ──► vault:8200        (KV secrets, scoped token via agent-token) │
 (edge net)              │   │        llm:8080         (llama.cpp, unsloth Qwen3-0.6B GGUF)        │
                         │   │        ranker:80        (TEI bge-reranker-base, /rerank)           │
                         │   │        host.docker.internal:8929 (GitLab PAT tool — optional)      │
                         │   └──► otel-collector:4317 ──► tempo:4317 ──► grafana ◄── prometheus   │
                         └────────────────────────────────────────────────────────────────────────┘
  model-init (edge only) downloads the GGUF once into the agent-models volume.
  vault-init  (internal)  seeds secret/agent/* and mints the least-privilege agent token.
```

Two Docker networks:

- `agentops` — `internal: true`; all east-west traffic. **No egress and no published ports work on it.**
- `agentops-edge` — normal bridge; carries host-published ports (`agent-api`, `vault`, `llm`, `ranker`, `prometheus`, `grafana`) and outbound downloads (`model-init`, `ranker` model pull).

## 2. Prerequisites

| Requirement | Minimum | Verified on the course VM |
|---|---|---|
| Docker Engine + Compose v2 | any current | yes |
| RAM | **≥ 12 GiB recommended** | 9.7 GiB works but is tight (see §8) |
| Disk | ~6 GiB free | images ~3 GB + GGUF 378 MB + TEI weights ~1.1 GB |
| Egress | huggingface.co + registries | required once for models/images |
| Python 3.12 | only for local `verify.py` | optional |

Ports used (all bound to `127.0.0.1`): `8085` api · `8201` vault UI · `8799` llm · `8798` ranker · `9090` prometheus · `3000` grafana.

> **Shared-VM port rule:** the L05-05 platform already owns host `:8080` (Jenkins) and `:8200` (platform Vault) — this stack deliberately uses `8085`/`8201`. If a port collides on your machine, remap the left-hand side of the `ports:` entry.

## 3. Configuration — `.env`

```bash
cp .env.example .env   # then edit every change-this-* value
```

| Variable | Required | Purpose |
|---|---|---|
| `VAULT_DEV_ROOT_TOKEN_ID` | yes | Root token used **only** by `vault-init` (agent-api never sees it). Also the Vault UI login. |
| `AGENT_API_TOKEN_ANALYST` / `_SUPERVISOR` | yes | Bearer tokens; seeded into `secret/agent/api-tokens`, env fallback if Vault off. |
| `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` | yes | Grafana login. |
| `AGENT_PLANNER` | no (default `deterministic`) | `deterministic` = regex planner; `llm` = OpenAI-compatible planner. |
| `AGENT_STORE` | no (default `sqlite`) | `sqlite` = durable approvals + run memory in `agent-data` volume. |
| `GITLAB_URL` / `GITLAB_PAT` | optional | Enables `gitlab.pipeline_status` (real REST call, PAT from Vault). On a shared VM use `http://host.docker.internal:8929`. |
| `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY` | needed if `AGENT_PLANNER=llm` | Defaults point at the in-stack `llm` service; key is a Vault-held dummy (local endpoint needs none). |
| `LLM_MODEL_FILE` / `LLM_MODEL_REPO` | no | Which GGUF `model-init` downloads (`unsloth/Qwen3-0.6B-GGUF`, `Q4_K_M` by default). |
| `LLM_TIMEOUT_SECONDS` | no (default 180) | CPU inference on a loaded host takes 1–2 minutes end-to-end (~280 tokens at 4–5 tok/s observed); do not lower below ~90. |
| `RANKER_URL` / `RANKER_MODEL_ID` | no | `http://ranker:80`, `BAAI/bge-reranker-base`. Unset → reranking disabled (fail-open). |

## 4. Deploy

```bash
cd labs/L06-05-secure-agentops     # or your synced copy (~/l0605 on the course VM)
docker compose up -d --build
docker compose ps
```

Startup order is enforced by `depends_on`: `vault` → `vault-init` (seeds + mints token, then exits) → `data-init` → `agent-api`; `model-init` (GGUF download) → `llm`; `tempo` → `otel-collector` → `grafana`.

Expected after first boot:

```
docker compose logs vault-init    # "seeding secret/agent/api-tokens" ... "done"
docker compose logs model-init    # "[model-init] done: Qwen3-0.6B-Q4_K_M.gguf (378M)"
docker compose logs llm           # "listening on http://0.0.0.0:8080"
docker compose logs ranker        # "Ready"  (first boot downloads ONNX weights ~40 s)
```

## 5. Verify

```bash
curl -fsS http://127.0.0.1:8085/healthz
# {"status":"ok","mode":"deterministic","secrets":"vault","memory":"sqlite","ranker":"tei"}
```

`ranker:"tei"` in `healthz` proves the reranker is wired. Field reference: `mode` = active planner, `secrets` = vault|env, `memory` = sqlite|none.

Smoke test (token = your `AGENT_API_TOKEN_ANALYST`):

```bash
curl -s http://127.0.0.1:8085/agent/run \
  -H "Authorization: Bearer $ANALYST_TOKEN" -H 'content-type: application/json' \
  -d '{"message":"what is the balance of account ACCT-1001 please"}'
```

Local validation suite (runs without Docker):

```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r agent/requirements.txt
python validation/verify.py                  # VALIDATION: PASS — required files + unit tests
```

## 6. Sovereign LLM mode

The stack ships a fully local planner path — nothing leaves the VM:

```bash
# .env
AGENT_PLANNER=llm
LLM_BASE_URL=http://llm:8080/v1
LLM_TIMEOUT_SECONDS=180
```

```bash
docker compose up -d --no-deps agent-api
curl -fsS http://127.0.0.1:8085/healthz    # "mode":"llm"
```

Send a message with **no regex pattern** — only the LLM can plan it:

```bash
curl -s http://127.0.0.1:8085/agent/run -H "Authorization: Bearer $ANALYST_TOKEN" \
  -H 'content-type: application/json' \
  -d '{"message":"could you summarise what you remember about my last requests"}'
```

The boundary still holds: the model **proposes** a `{tool_name, arguments}` plan; `ToolGateway` **disposes** (allowlist, roles, approval). A malformed/unreachable model answer fails closed: `{"status":"denied","reason":"llm_*"}`.

Direct learner probes:

```bash
curl -s http://127.0.0.1:8799/v1/models                                   # llama.cpp model list
curl -s http://127.0.0.1:8798/rerank -H 'content-type: application/json' \
  -d '{"query":"account balance","texts":["show account balance","transfer funds"]}'
```

> Switching back: `AGENT_PLANNER=deterministic` + `docker compose up -d --no-deps agent-api`. No rebuild needed — the planner is chosen at runtime.

## 7. GitLab PAT tool (optional)

On the shared VM, reuse the PAT minted by L05-06 (`d2ai-lab-pat-0123456789` in that lab's `.env`):

```bash
# .env
GITLAB_URL=http://host.docker.internal:8929
GITLAB_PAT=<pat>
docker compose up -d   # vault-init re-seeds secret/agent/gitlab; api picks it up
```

`gitlab.pipeline_status` then performs a real `GET /api/v4/projects/1/pipelines` with the Vault-held PAT. `extra_hosts: host-gateway` is already configured in compose.

## 8. Operations & troubleshooting

Symptoms and fixes actually hit on the course VM:

| Symptom | Cause | Fix |
|---|---|---|
| Published port unreachable | service only on `agentops` (`internal`) net | put the service on `agentops-edge` too |
| `ports are not available: 8080/8200` | L05-05 Jenkins/Vault already bound | use `8085`/`8201` (already default) |
| New code not live after `up -d` | compose reuses the old image | `docker compose build agent-api` then `up -d --no-deps agent-api` |
| `docker cp` fails read-only | `read_only: true` rootfs (by design) | rebuild the image — no hot-patching |
| `denied: llm_unreachable: ReadTimeout` | planner timeout shorter than real generation time (~280 tokens ≈ 90–120 s on a loaded CPU) | `LLM_TIMEOUT_SECONDS=180` (default since `49d4174`/`85813d7`+); also check llm isn't busy: restart `data2ai-agent-llm` |
| `docker`/`compose` commands stall minutes | load ~60 during TEI+llama.cpp warmup on a 9.7 GiB VM | **wait** — dockerd recovers; don't interrupt |
| `ranker` re-downloads weights | `ranker-cache` volume recreated | keep the volume; don't `down -v` casually |
| `invalid_bearer_token` with a correct-looking token | typo seeded into Vault | read back: `docker exec data2ai-agent-api env` / Vault UI `secret/agent/api-tokens` |
| Tempo crash-loop `field compactor not found` | Tempo 3.x config on a 2.x yaml | pinned `grafana/tempo:2.10.11` — keep it |
| OTel `DEADLINE_EXCEEDED` spam in api logs | collector/tempo busy during warmup | transient; clears when load settles |

### Memory/durability checks

```bash
docker exec data2ai-agent-api python -c \
  "import sqlite3; print(sqlite3.connect('/data/agent.db').execute('select count(*) from runs').fetchone())"
docker restart data2ai-agent-api && sleep 5
curl -s http://127.0.0.1:8085/agent/memory -H "Authorization: Bearer $ANALYST_TOKEN"   # history survives
```

### Reset

```bash
docker compose down            # keeps volumes: GGUF, TEI weights, sqlite, grafana
docker compose down -v         # DELETES models + memory + observability data (re-downloads ~1.5 GB)
```

To re-seed Vault only: `docker compose up vault-init` (idempotent — `kv put` overwrites).

## 9. Where things live

| Item | Location |
|---|---|
| Agent code | `agent/app/` (`planner.py`, `gateway.py`, `secrets.py`, `memory.py`, `rank.py`, `tools.py`, `auth.py`) |
| Policy | `agent/config/policy.yaml` (tool allowlist, arg validation, approval rules) |
| Vault seed + policy | `vault/seed.sh`, `vault/policy.hcl` |
| Model fetcher | `models/fetch.sh` (idempotent, atomic `.part` → rename) |
| Compose | `docker-compose.yml` (two networks, hardening flags on `agent-api`) |
| Observability configs | `observability/{otel,prometheus,tempo,grafana}` |
| Screenshots of a verified run | `assets/l06-05-*.png` |

## 10. Security notes for delivery

- `.env` holds **lab** secrets; rotate anything reused elsewhere. Vault dev mode keeps data in memory — acceptable for class, not for production.
- `agent-api` runs as uid 10001, `read_only` rootfs, `cap_drop: ALL`, `no-new-privileges`, `pids_limit`, mem/cpu caps — keep them.
- The scoped Vault token (`agent-read` policy, `period=768h`) can only read `secret/data/agent/*`; the root token never enters the agent container.
- Approvals are bound to requester + tool + arguments and are single-use; replay returns `denied: approval_not_usable`.
