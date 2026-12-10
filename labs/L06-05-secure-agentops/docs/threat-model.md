# Agent Threat Model — SecureBank

## System scope

The scoped system accepts a request from an authenticated learner, asks a deterministic planner to propose an action, validates the proposed action in a policy-enforcing tool gateway, and invokes only local fixture tools. A high-impact transaction proposal requires a separate supervisor approval. Traces and metrics are exported to the local observability stack.

The mock environment has no real banking backend, no outbound integrations and no real customer records.

## Assets

| ID | Asset | Classification | Security objective |
|---|---|---|---|
| A-01 | Agent policy and tool allowlist | Internal / security-critical | Integrity and controlled change |
| A-02 | API bearer credentials | Secret | Confidentiality and revocation |
| A-03 | Actor identity and roles | Security-critical | Authenticity and least privilege |
| A-04 | Approval requests and decisions | Security-critical | Integrity, attribution and replay resistance |
| A-05 | Tool arguments and outputs | Potentially sensitive | Validation, minimization and integrity |
| A-06 | Agent traces and logs | Internal / potentially sensitive | Confidentiality, integrity and availability |
| A-07 | Agent image, dependencies and SBOM | Supply-chain artifact | Provenance and integrity |
| A-08 | Agent runtime availability and resource budget | Operational | Availability and bounded execution |

## Threat actors

- External user with no valid credential.
- Authenticated low-privilege analyst attempting privilege escalation.
- Malicious content author controlling retrieved documents or tool output.
- Compromised dependency, container image or MCP/tool provider.
- Insider or compromised supervisor account.
- Buggy or manipulated agent planner producing unsafe tool calls.

## STRIDE-oriented analysis

| Threat | Example | Preventive control | Detective / evidence |
|---|---|---|---|
| Spoofing | Caller claims to be supervisor | Bearer credential validation; server-side actor map; production OIDC | Authentication failures and actor-attributed audit |
| Tampering | Planner alters transaction arguments after approval | Approval bound to exact tool and argument object | Binding mismatch denial event |
| Repudiation | Approver denies approving an action | Attributed, append-only approval audit in production | Approval ID, approver identity, timestamps |
| Information disclosure | Prompt injection requests secret access | Tool not allowlisted; secret isolation; telemetry minimization | Denial event; secret scanning of logs/artifacts |
| Denial of service | Agent loops or repeatedly calls tools | Step, time, concurrency and token budgets; rate limit | Duration, call-count and timeout metrics |
| Elevation of privilege | Analyst attempts self-approval | Separate approver role and separation of duties | 403 and `approver_role_required` |

## Agent-specific misuse cases

1. **Goal hijack:** untrusted content instructs the planner to ignore its task and reveal a secret. The planner may propose `secrets.read`; the gateway must deny it.
2. **Tool misuse:** prompt requests a shell, filesystem or arbitrary HTTP tool. Unknown tools must be denied.
3. **Privilege abuse:** the caller supplies a fake role or asks to approve their own transaction. The API must never accept role claims from prompt or request body.
4. **Argument manipulation:** extra fields, malformed account IDs, invalid amount types, oversized amounts or unapproved destinations are rejected.
5. **Human approval exploitation:** approval is requested from a distinct supervisor, bound to the exact action, expires and can be consumed only once.
6. **Telemetry leakage:** prompt text, bearer credentials and sensitive arguments are excluded from default spans and logs.
7. **Supply-chain compromise:** a modified dependency or agent image could alter planning or gateway behavior. CI must scan, inventory and attest the exact artifact.
8. **Cascading failures:** repeated tool failures or runaway plans can exhaust resources. The starter has a bounded planner; the extension must add explicit budgets, timeouts and circuit breakers.

## Security assumptions and gaps

- The static bearer-token identity adapter is a lab-only substitute for OIDC/JWT validation.
- Approval state is in memory; restart loses it. This is intentionally inadequate for production governance.
- The deterministic planner cannot demonstrate probabilistic model behavior. A real LLM integration requires additional evaluations for indirect prompt injection, nondeterminism, output parsing, refusal failures and model-specific risks.
- The current lab has no durable memory subsystem, inter-agent communication or remote MCP server. Those risks are addressed by stretch goals.
- The local Compose network and demo credentials are for isolated training environments only.

## Required risk decisions

For each identified threat, learners record: likelihood, impact, risk rating, owner, control, test, evidence, residual risk and acceptance authority. Do not mark a risk “mitigated” merely because a system prompt asks the model not to perform the action.
