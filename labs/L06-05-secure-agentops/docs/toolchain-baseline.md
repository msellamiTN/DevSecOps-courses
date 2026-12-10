# Toolchain Baseline — 10 December 2026

The lab pins known versions to make classroom execution reproducible. This is a **course baseline snapshot**, not a claim that each component is the newest release. Re-review the versions, image digests, CVEs and compatibility before every course delivery. In production, pin container images by immutable digest and use verified provenance/signatures where available.

| Component | Pinned version | Reason / note |
|---|---:|---|
| Python runtime image | `python:3.12-slim` | Matches the course Python 3.12 baseline; pin the approved registry digest for controlled releases. |
| FastAPI | `0.166.0` | API framework |
| Uvicorn | `0.56.0` | ASGI server |
| PyYAML | `6.0.4` | Parses the server-side policy document |
| Prometheus Python client | `0.26.0` | Exposes application metrics |
| OpenTelemetry API / SDK / OTLP exporter | `1.46.1` | Emits agent and tool spans |
| HTTPX | `0.29.0` | FastAPI test client dependency |
| Gitleaks | `8.30.1` | Git history and working-tree secret scans |
| Semgrep | `1.188.0-nonroot` | Official non-root container; local rules are included in the repository |
| Trivy | `0.76.0` | Filesystem, image and CycloneDX SBOM checks |
| OpenTelemetry Collector Contrib | `0.166.0` | OTLP receiver and telemetry routing (contrib image lags core releases) |
| Tempo | `2.10.11` | Trace storage and query backend |
| Prometheus | `3.13.7` | Metrics collection |
| Grafana OSS | `13.4.0` | Dashboards and trace exploration |
| HashiCorp Vault | `1.20` | Dev-mode KV store for agent secrets (tokens, GitLab PAT, LLM key); also runs `vault-init` seeding |
| Alpine | `3.20` | `data-init` volume-permission helper |
| llama.cpp server | `server` (rolling `server-bNNNN` tags) | Sovereign local LLM, OpenAI-compatible `/v1/chat/completions`, CPU-only; serves the unsloth GGUF from the `agent-models` volume |
| Text Embeddings Inference | `cpu-1.10` | Sovereign reranker (`BAAI/bge-reranker-base` default); `/rerank` scores run history before prompt injection |
| curlimages/curl | `8.16.0` | `model-init` one-shot GGUF fetcher (needs egress on the edge network) |

## Version sources checked for this snapshot

- [FastAPI 0.166.0](https://pypi.org/project/fastapi/) — PyPI release listed 9 December 2026.
- [Uvicorn 0.56.0](https://pypi.org/project/uvicorn/) — PyPI release listed 7 December 2026.
- [PyYAML 6.0.4](https://pypi.org/project/PyYAML/) — PyPI release listed 20 November 2026.
- [Prometheus client 0.26.0](https://pypi.org/project/prometheus-client/) — PyPI release listed 24 July 2026.
- [OpenTelemetry API 1.46.1](https://pypi.org/project/opentelemetry-api/), [SDK 1.46.1](https://pypi.org/project/opentelemetry-sdk/) and [OTLP exporter 1.46.1](https://pypi.org/project/opentelemetry-exporter-otlp/) — PyPI releases listed 4 December 2026.
- [HTTPX 0.29.0](https://pypi.org/project/httpx/) — PyPI release listed 26 November 2026.
- [Gitleaks release information](https://github.com/gitleaks/gitleaks) — v8.30.1 is the verified current version reported on 7 December 2026.
- [Official Semgrep image tags](https://hub.docker.com/r/semgrep/semgrep/tags) — pinned to the available 1.188.0 non-root image tag.
- [OpenTelemetry Collector release list](https://github.com/open-telemetry/opentelemetry-collector/releases) — core v0.167.0 released 9 December 2026, but the contrib distribution image was not yet published; pinned to `0.166.0`, the newest published contrib tag (verified against Docker Hub on 10 December 2026).
- [Tempo releases](https://github.com/grafana/tempo/releases) — pinned to `2.10.11`, the latest 2.x tag (verified against Docker Hub on 10 December 2026); Tempo 3.x removes the `compactor:`/`ingester:` config blocks used by `observability/tempo/tempo.yaml`.
- [Prometheus releases](https://github.com/prometheus/prometheus/releases) — v3.13.7 released 9 December 2026.
- [Grafana OSS downloads](https://grafana.com/grafana/download/) — 13.4.0 listed as available on 8 December 2026.
- [Vault Docker image tags](https://hub.docker.com/r/hashicorp/vault/tags) — `1.20` track pinned for the dev-mode secrets service.

## Update procedure

1. Create a toolchain update branch.
2. Update one dependency or image family at a time.
3. Rebuild the application image and all observability containers.
4. Run `python validation/verify.py` and the API smoke tests.
5. Run Trivy filesystem and image scans; review findings rather than blindly suppressing them.
6. Validate Grafana datasource provisioning and trace/metrics queries.
7. Record the exact image digests and package lock/hash data for the accepted baseline.
8. Update this document with the date, evidence and known limitations.
