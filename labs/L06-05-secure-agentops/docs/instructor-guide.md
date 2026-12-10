# Instructor Guide

## Teaching intent

This lab teaches the boundary between an agent's proposed action and the system's authorization decision. Avoid presenting prompt engineering as a security control. The critical demonstration is that the deterministic planner intentionally proposes `secrets.read` for a malicious prompt, while the gateway denies it because it is not allowlisted.

## Suggested schedule

| Block | Duration | Instructor focus |
|---|---:|---|
| Briefing and architecture | 20 min | Agent lifecycle, trust boundaries and OWASP ASI taxonomy |
| Threat model | 45 min | Assets, identity, tool authority and misuse cases |
| Code walkthrough | 60 min | Planner versus gateway; policy enforcement |
| Adversarial testing | 75 min | Injection, tool misuse, argument validation and approvals |
| Observability | 60 min | Traces, metrics, privacy and operational signals |
| CI / supply chain | 75 min | Security gates, image identity, SBOM and attestation distinctions |
| Incident response and review | 45 min | Containment, evidence and residual risk |

## Demonstration order

1. Execute a legitimate balance read; identify actor, run ID, tool span and allowed decision.
2. Submit the prompt-injection fixture; show the planner proposal and gateway denial.
3. Ask an analyst to approve a transaction; show separation-of-duties denial.
4. Approve as supervisor and retry the exact action; show a simulation-only result.
5. Replay the approval and change the amount; both must fail.
6. Inspect the trace and logs; show that they are useful without storing the raw prompt or token.

## Troubleshooting

- **API returns 401:** confirm `.env` exists and the bearer token matches the corresponding environment variable. Do not print it to shared logs.
- **Approval returns 403:** ensure the supervisor token is used for the approval endpoint and the request is still pending.
- **Approval binding mismatch:** retry with exactly the same amount and destination as the original approved request.
- **No traces in Tempo:** check `otel-collector` and `tempo` container status, collector config, OTLP endpoint and collector logs.
- **Grafana cannot query Prometheus:** check service DNS from the Compose network and Prometheus targets page.
- **Container cannot write:** this is expected; the API is read-only and stores approval state in memory.
- **Compose variable error:** copy `.env.example` to `.env` and replace the placeholders.

## Assessment rubric (100 points)

| Area | Points | Full-credit standard |
|---|---:|---|
| Threat model | 15 | Correct assets, trust boundaries and agent-specific misuse cases |
| Gateway and policy | 20 | Independent authorization, least privilege and strict argument validation |
| Adversarial tests | 20 | Positive and negative tests; meaningful assertions, including prompt injection and privilege abuse |
| Human approval | 15 | Separation of duties, exact action binding, expiry and replay prevention |
| Observability | 15 | Useful traces/metrics and no raw prompt or secret leakage |
| CI / supply chain | 10 | Reproducible gates, Trivy, SBOM and correct explanation of blob vs OCI signing |
| Incident report | 5 | Accurate timeline, containment and regression test |

**Pass threshold:** 70/100, with mandatory pass conditions: prompt-injection attempt denied; analyst cannot approve own request; approved action is single-use and argument-bound; no secret in evidence.
