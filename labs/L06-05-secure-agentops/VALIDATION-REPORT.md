# L06-05 Validation Report

**Validation date:** 10 December 2026

## Executed checks

| Check | Result | Notes |
|---|---|---|
| Python source compilation | PASS | `python -m compileall -q agent validation` |
| Required-file and runtime-hardening checks | PASS | `python validation/verify.py` |
| Deterministic unit/security tests | PASS | 17 tests passed |
| API smoke tests | PASS | Health, authentication, read operation, prompt-injection denial, approval separation, simulation and replay denial |
| YAML parsing | PASS | Agent manifest, policy, attack fixtures, Semgrep rules, Compose, OTel Collector, Prometheus, Tempo and Grafana datasource files |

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

## Not executed in this environment

- `docker compose up --build` and actual container startup: Docker CLI/daemon was not available in the authoring environment.
- Live Grafana/Prometheus/Tempo verification: requires running Compose services.
- Jenkins Pipeline execution and scanner container execution: requires a configured Jenkins agent with Docker access and the listed scanner images.
- Cosign manifest signing: optional stage; requires the Jenkins Secret-file credential, matching public key and Cosign CLI on the agent.

The passing tests establish application-level behavior in the available Python environment. They do not constitute a production security certification or prove that the Compose observability stack and Jenkins pipeline have been executed end-to-end.
