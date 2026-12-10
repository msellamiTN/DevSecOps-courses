# Architecture and Trust Boundaries

## Runtime view

```mermaid
flowchart TB
  USER[User / Learner]
  AUTH[Bearer token adapter\nserver-side actor mapping]
  API[Agent API]
  PLAN[Planner: mock or real LLM\nuntrusted proposal]
  POLICY[Policy engine\nallowlist + schema + limits]
  GATE[Tool gateway]
  APPROVAL[Approval store\nseparation of duties + TTL + one-use]
  MEM[Run memory\nSQLite, per-actor history]
  RANK[Reranker\nTEI cross-encoder, fail-open]
  LLM[Sovereign LLM\nllama.cpp + unsloth GGUF]
  VAULT[Vault KV\ntokens, PAT, LLM key]
  READ[Read-only fixture tools]
  TX[Transaction simulator\nno external side effect]
  GL[GitLab tool\nreal REST call, PAT from Vault]
  OTEL[OpenTelemetry SDK]
  COL[OTel Collector]
  T[Tempo]
  P[Prometheus]
  G[Grafana]

  USER --> AUTH --> API --> PLAN --> GATE
  AUTH -. expected tokens .-> VAULT
  GATE --> POLICY
  POLICY -->|allowed read| READ
  POLICY -->|gitlab.pipeline_status| GL
  GL -. PAT lookup .-> VAULT
  POLICY -->|approval required| APPROVAL
  APPROVAL -->|approved and exact binding| TX
  API -. history .-> MEM
  MEM -. recent runs .-> RANK
  RANK -. ranked context .-> PLAN
  PLAN -. chat/completions .-> LLM
  LLM -. key lookup .-> VAULT
  API -. spans .-> OTEL
  GATE -. decision spans .-> OTEL
  OTEL --> COL
  COL --> T
  COL --> P
  P --> G
  T --> G
```

## Trust boundaries

| Boundary | Untrusted input | Required control |
|---|---|---|
| TB-01 User → API | Natural-language prompt and bearer credential | Authentication, request size limit, rate limit in production, no role claims accepted from request body |
| TB-02 Planner → Gateway | Tool name and arguments proposed by planner/model | Independent allowlist, actor authorization, strict schema validation and business constraints |
| TB-03 Gateway → Business tool | Tool arguments and downstream operation | Typed interface, scoped identity, idempotency, timeout, transaction limits and audit |
| TB-04 Human approver → Approval service | Approval intent | Distinct approver identity, separation of duties, exact-action binding, expiry and replay prevention |
| TB-05 Agent → Telemetry | Prompts, model output, arguments and secret-bearing context | Data minimization, redaction, no raw prompts/secrets by default, access-controlled telemetry |
| TB-06 CI → Runtime | Agent source, dependency graph and image | Tests, SAST, secret scanning, SBOM, image scan, signed artifact and verified promotion |
| TB-07 Runtime → Vault | Scoped token, secret paths | Least-privilege `agent-read` policy, read-only mount, no root token in agent container, env fallback only outside Vault |
| TB-08 Planner → LLM endpoint | User prompt + memory context sent upstream | No secrets/credentials in prompts, TLS + API key from Vault, timeout, fail-closed on errors |
| TB-09 Memory → Planner/Tool | Prior run records | Per-actor scoping, no raw secrets stored, SQLite file inside container volume — production needs encryption at rest and retention |

## Security invariant

A natural-language instruction, model output, memory record or tool response **never grants permission**. Authorization is derived from a verified principal and the server-side policy. The tool gateway must deny unknown tools and unknown argument fields.

## Sequence: approval-gated transaction

```mermaid
sequenceDiagram
  autonumber
  actor U as Analyst
  participant A as Agent API / Planner
  participant G as Tool Gateway
  participant P as Policy Engine
  actor H as Supervisor
  participant T as Transaction Simulator
  U->>A: Transfer 75 to ACCT-2002
  A->>G: transaction.execute(75, ACCT-2002)
  G->>P: authorize analyst + tool + arguments
  P-->>G: allowed to request, approval required
  G-->>U: approval_required + request_id
  H->>G: approve(request_id)
  G->>P: verify approver role and separation of duties
  P-->>G: approver permitted
  G-->>H: approved
  U->>A: Repeat exact request + approval_id
  A->>G: transaction.execute(75, ACCT-2002, approval_id)
  G->>P: revalidate actor, tool and arguments
  P-->>G: allowed
  G->>G: consume approval once; bind exact action
  G->>T: simulated execution
  T-->>G: SIMULATED_ONLY
  G-->>U: simulated result
```

## Observability contract

- `invoke_agent` span represents one agent run.
- `execute_tool` span represents one proposed tool invocation.
- Attributes include agent name, operation, tool name, run identifier and policy decision.
- Metrics include total agent runs, tool decisions, approval decisions and request duration.
- Structured logs include event, actor ID, tool name, run ID and decision only.
- Do not store raw prompts, access tokens, secret values, account balances linked to real customers or full tool arguments in telemetry.

OpenTelemetry GenAI agent/tool semantic conventions are currently marked Development. Pin the convention revision in a real deployment and treat this lab's attributes as a mapping, not a stable compatibility guarantee.
