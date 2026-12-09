# L05-05 — Version Manifest

Baseline reviewed: **2026-12-09**. These are the package's selected training versions, not a statement that every upstream component is the newest release or that the combination has been runtime-tested.

| Component | Selected version / tag | Notes |
|---|---|---|
| Jenkins controller | `jenkins/jenkins:2.580.3-lts-jdk21` | Exact LTS line/tag; validate plugin compatibility. |
| Jenkins inbound agent | `jenkins/inbound-agent:3398.v6017b_7079644-1-jdk21` | Versioned tag; pin digest after pulling for target architecture. |
| HashiCorp Vault | `hashicorp/vault:1.20` | Development server only; not production deployment guidance. |
| Dependency-Track API / frontend | `5.2.2` | v5 configuration; do not reuse a v4 database volume as-is. |
| PostgreSQL | `16-alpine` | Pin image digest for controlled cohort releases. |
| Prometheus | `3.13.7` | Local metrics collection. |
| Grafana | `13.4.0` | Local dashboards. |
| Loki | `3.7.0` | Single-node filesystem-backed lab profile. |
| Grafana Alloy | `1.22.0` | Docker log collection via restricted socket proxy. |
| Semgrep | `1.188.0` | Installed in the scanner-agent image. |
| Trivy | `0.77.0` | Installed in the scanner-agent image. |
| Syft | `1.57.2` | Installed in the scanner-agent image. |
| Cosign | `3.1.6` | Installed in the scanner-agent image. |
| Docker socket proxy | `tecnativa/docker-socket-proxy:3.4` | Still a sensitive API client; internal network only. |

## Immutable image policy

The Compose file and `.env.example` pin human-readable version tags for repeatability. Before a course cohort or controlled release:

1. Pull each selected image for the target architecture.
2. Verify vendor provenance/signature where available.
3. Record the full manifest digest (`repo:tag@sha256:...`).
4. Replace version tags with verified digests in the release Compose file.
5. Run Compose validation and integration tests against that exact set.

Official release/tag references:

- Jenkins inbound agent: https://hub.docker.com/r/jenkins/inbound-agent/tags
- Dependency-Track: https://github.com/DependencyTrack/dependency-track/releases
- Semgrep: https://github.com/semgrep/semgrep/releases
- Trivy: https://github.com/aquasecurity/trivy/releases
- Syft: https://github.com/anchore/syft/releases
- Cosign: https://github.com/sigstore/cosign/releases
- Prometheus: https://github.com/prometheus/prometheus/releases
- Grafana: https://github.com/grafana/grafana/releases
- Loki: https://github.com/grafana/loki/releases
- Alloy: https://github.com/grafana/alloy/releases
