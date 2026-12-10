# Security Controls and Evidence Contract

| Control ID | Control objective | Implementation in this lab | Evidence | Acceptance test |
|---|---|---|---|---|
| AG-01 | Authenticate caller | Bearer token mapped server-side to actor | Redacted HTTP response and auth test | Missing/invalid token returns 401 |
| AG-02 | Least-privilege tool access | Server-side tool allowlist and role policy | `policy.yaml` and denial tests | Unknown tool and unknown actor denied |
| AG-03 | Validate tool arguments | Exact-key validation, type/range/format constraints | Test output | Extra fields, bad IDs and excessive amount denied |
| AG-04 | Enforce human approval | Separate approver role and separation of duties | Approval sequence evidence | Analyst cannot approve own request |
| AG-05 | Prevent approval replay | Expiry, exact argument binding and single-use consumption | Replay and mutation test output | Replayed or altered request denied |
| AG-06 | Limit side effects | Mock-only transaction simulator | API result `SIMULATED_ONLY` | No external transaction backend configured |
| AG-07 | Preserve auditability | Run ID, actor, tool and decision in structured log / spans | Trace and log export | Decision can be reconstructed without raw prompt |
| AG-08 | Protect telemetry | No raw prompt, token or secret attributes | Privacy inspection | No secrets or raw prompts in traces/logs |
| AG-09 | Secure build inputs | Secret scan, SAST, tests, dependency checks | Pipeline logs | Pipeline fails on configured security failure |
| AG-10 | Supply-chain transparency | Trivy scan and CycloneDX SBOM | Trivy JSON and SBOM | SBOM exists and references the scanned image |
| AG-11 | Runtime hardening | Non-root user, read-only filesystem, cap drop, no-new-privileges and resource limits | `docker inspect` output | Container runs as UID 10001 and has no added caps |
| AG-12 | Operational observability | Metrics and OpenTelemetry traces | Grafana dashboard and Tempo traces | Allowed and denied calls visible separately |

## Evidence layout

```text
practice/
├── 00-environment.txt
├── threat-model.json
├── attack-surface-review.md
├── policy-review.md
├── security-test-results.txt
├── observability/
│   ├── dashboard.json
│   ├── trace-review.md
│   └── privacy-review.md
├── ci/
│   ├── pipeline-log.txt
│   ├── trivy.json
│   ├── sbom.cdx.json
│   ├── image-digest.txt
│   └── SHA256SUMS
└── incident-report.md
```

Never put `.env`, bearer tokens, private signing keys, real user records or unredacted prompt content in `practice/` or build artifacts.

## Required negative tests

- Invalid and missing bearer credentials.
- Unknown actor and unknown tool.
- Extra argument keys, malformed IDs and wrong argument types.
- Amount <= 0 and amount above policy maximum.
- Analyst self-approval and non-approver approval.
- Expired approval (stretch test with a short TTL).
- Replayed approval.
- Approval reused with mutated amount or destination.
- Attempt to retrieve a secret or execute shell access.
- Missing collector / telemetry exporter failure must not cause the authorization layer to permit a tool call.
