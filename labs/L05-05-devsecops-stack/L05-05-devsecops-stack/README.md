# L05-05 — Data2AI DevSecOps Stack

**Local self-hosted training reference:** Jenkins control plane + isolated scanner agent, Vault, Dependency-Track 5.x, SAST, image/filesystem scanning, SBOM, optional Cosign verification, Prometheus, Grafana, Loki and Alloy.

> **Important assurance statement:** this is a training/reference scaffold, not a production-ready security platform. It has not been runtime-tested with Docker in this environment. The Compose/YAML/JSON/shell files are statically checked only. Validate image availability, plugin resolution, the Dependency-Track v5 environment settings, Alloy syntax and all integrations on the target host before teaching. Production requires immutable image digests, TLS, external identity, durable audit storage, least privilege, backups, ephemeral build agents and an independently managed builder.

## Architecture

```mermaid
flowchart TB
  DEV[Developer / Pull Request] --> SCM[Git Repository]
  SCM --> J[Jenkins Controller<br/>Orchestration only]
  J <-->|Inbound WebSocket| A[Dedicated Jenkins Agent<br/>Semgrep / Trivy / Syft / Cosign]
  A -->|SBOM upload| DT[Dependency-Track API]
  DT --> DB[(PostgreSQL)]
  A -->|Scoped secret check| V[HashiCorp Vault]
  subgraph OBS[Security Observability]
    P[Prometheus] --> G[Grafana]
    L[Loki] --> G
    AL[Grafana Alloy] --> L
  end
  J -. metrics .-> P
  V -. metrics .-> P
  DT -. metrics .-> P
  AL -. container logs .-> J
  AL -. container logs .-> V
  AL -. container logs .-> DT
```

## Included components

| Domain | Components | Responsibility |
|---|---|---|
| CI/CD | Jenkins LTS + Configuration as Code | Orchestration; built-in executors set to zero |
| Execution | Separate inbound agent | Non-root scanner execution outside the controller |
| Secrets | Vault dev server | Training KV secret and restricted token policies |
| SAST | Semgrep | Source-code security patterns |
| Filesystem/image scan | Trivy | Vulnerabilities, misconfiguration and secrets |
| SBOM | Syft | CycloneDX inventory |
| Signature verification | Cosign | Optional verification of an externally built image |
| SCA | Dependency-Track 5.2.2 + PostgreSQL 16 | BOM ingestion and component analysis |
| Observability | Prometheus, Grafana, Loki, Alloy | Metrics, logs, dashboards |

## Package layout

```text
.
├── compose.yaml
├── .env.example
├── Jenkinsfile
├── README.md
├── THREAT-MODEL.md
├── RUNBOOK.md
├── ACCEPTANCE-CHECKLIST.md
├── jenkins/controller/       # Controller image, plugin catalog, init Groovy
├── jenkins/agent/            # Scanner-agent Dockerfile
├── jenkins/casc/             # Controller config (zero executors)
├── rules/                    # Data2AI Semgrep rule + positive/negative tests
├── vault/policies/           # Scoped metrics and Jenkins policies
├── prometheus/               # Scrape config and alert rules
├── loki/                     # Local Loki configuration
├── alloy/                    # Docker log discovery and best-effort redaction
├── grafana/provisioning/     # Datasources and starter dashboard
├── scripts/                  # Bootstrap, static validation, health checks
└── secrets/                  # Local-only secret files (not committed)
```

## Prerequisites

- Docker Engine and Docker Compose v2.
- Git, `curl`, `jq`, `openssl`, Python 3 and PyYAML on the host (PyYAML is used by the static validation script).
- Linux x86-64 recommended for the supplied scanner-agent Dockerfile. Adapt the binary release URLs for ARM64.
- Outbound access to registries and scanner vulnerability databases during first initialization.

## 1. Configure environment

```bash
cp .env.example .env
```

Edit `.env`. Replace placeholders with unique training values. Generate random values, for example:

```bash
openssl rand -hex 32   # VAULT_DEV_ROOT_TOKEN_ID
openssl rand -hex 32   # DEPLOY_TOKEN
openssl rand -hex 24   # DTRACK_DB_PASSWORD
```

Keep `.env` and every file under `secrets/` out of Git.

## 2. Create the initial services

The first validation call creates empty local files for the Compose file-backed secrets. It does not populate credentials.

```bash
bash scripts/validate-config.sh
docker compose config --quiet
docker compose build jenkins jenkins-agent
docker compose up -d jenkins vault dtrack-db dtrack-apiserver dtrack-frontend
```

The controller is configured with **zero executors**. Complete the Jenkins setup wizard at `http://127.0.0.1:8080`. Confirm/install the plugins listed in `jenkins/controller/plugins.txt`.

The plugin file is an initial plugin catalog; it does not yet lock plugin versions and transitive dependencies. Before a formal course release, resolve the plugin graph, test compatibility with the selected Jenkins LTS, and commit a tested plugin lock file.

## 3. Bootstrap Vault and local credentials

After Jenkins first-time setup, create a dedicated account `prometheus-metrics`, install the Prometheus plugin, and generate an API token for that account. Then run:

```bash
bash scripts/bootstrap-lab.sh
```

The script:

- creates a random Grafana admin password;
- starts/uses Vault in dev mode;
- enables KV v2 and seeds `secret/deploy/securebank`;
- creates a Vault metrics token restricted to `sys/metrics`;
- creates a Jenkins runtime token restricted to the one lab secret path;
- enables Vault audit logging to container stdout for Alloy collection;
- prompts for the Jenkins metrics API token and saves it locally.

The generated Vault tokens expire after 24 hours. Re-run the bootstrap when rotating them and update the Jenkins credential `vault-lab-token` from `secrets/jenkins_vault_token`.

**Do not use Vault dev mode or its root token in production.** This is an isolated learning profile with in-memory storage.

## 4. Create Jenkins credentials

Create these credentials in Jenkins (Manage Jenkins → Credentials):

| Credential ID | Type | Value |
|---|---|---|
| `vault-lab-token` | Secret text | Contents of `secrets/jenkins_vault_token` |
| `dtrack-api-key` | Secret text | Dependency-Track service-account API key with `BOM_UPLOAD` and the narrowly scoped project-creation permission required by `autoCreate=true` |
| `cosign-public-key` | Secret file, optional | Public key used to verify an external image |

The Vault root token must never be stored in Jenkins.

## 5. Configure the inbound agent

Create a permanent Jenkins node:

| Setting | Value |
|---|---|
| Node name | `d2ai-lab-agent` |
| Remote root | `/home/jenkins/agent` |
| Labels | `d2ai-lab` |
| Executors | `1` for this single-user training lab |
| Launch | Inbound agent / WebSocket |
| Usage | Only build jobs with matching label expressions |

Copy the generated node secret into `.env` as `JENKINS_AGENT_SECRET`, then start the agent:

```bash
docker compose --profile agent up -d jenkins-agent
```

The agent has no host Docker socket and runs as the non-root `jenkins` user. It is a **static** agent, so it is not a sufficient isolation boundary for mutually untrusted workloads. A production design should use ephemeral agents per job/trust class.

## 6. Start remaining services

```bash
docker compose up -d
```

Local interfaces (bound to loopback only):

| Service | URL |
|---|---|
| Jenkins | http://127.0.0.1:8080 |
| Vault | http://127.0.0.1:8200 |
| Dependency-Track frontend | http://127.0.0.1:8082 |
| Dependency-Track API host mapping | http://127.0.0.1:8081 |
| Prometheus | http://127.0.0.1:9090 |
| Grafana | http://127.0.0.1:3000 |

Grafana admin password is in `secrets/grafana_admin_password`. Loki and the Docker socket proxy are not host-published.

## 7. Run the Jenkins pipeline

Create a **Multibranch Pipeline** job from SCM using the root `Jenkinsfile`. Restrict it to the `d2ai-lab` label and protect the `main` branch with mandatory review. `TRUSTED_RELEASE` defaults to false. The credentialed Vault and Dependency-Track stages run only when `TRUSTED_RELEASE=true`, `BRANCH_NAME=main`, and the build is not a change-request build. Do not enable that parameter for pull requests or untrusted branches.

Pipeline sequence:

1. Identify the source commit and agent identity.
2. Check the scanner toolchain.
3. Run Semgrep using `p/default` and the Data2AI SQL f-string rule.
4. Run Trivy filesystem checks.
5. Retrieve one training secret from Vault through a scoped token (value is never printed).
6. Generate a CycloneDX SBOM using Syft.
7. Upload the SBOM to Dependency-Track.
8. Optionally scan an externally built image and verify its signature.
9. Archive evidence.

The pipeline does **not** build a container image. To preserve the controller/agent separation, builds belong on a separately managed isolated builder. The optional image stage fails on HIGH/CRITICAL vulnerability or secret findings; Cosign verification remains opt-in in this training profile and must be mandatory in a protected release workflow. Set `IMAGE_REF` to an immutable registry digest to scan an image built elsewhere. The current static training agent is not a production isolation boundary for mutually untrusted PR and release workloads; use separate ephemeral agents for those trust classes in production.

The BOM upload stage polls Dependency-Track's event token endpoint and waits for `COMPLETED`; a mere HTTP upload acknowledgement is not treated as a completed analysis. The pipeline fails on an explicit `FAILED`/unknown state or a bounded processing timeout. **This proves BOM processing completion, not that project policy findings are below an approved threshold.** The current Jenkinsfile does not query and enforce Dependency-Track policy violations; review the project findings before release, or implement and test a separate policy-evaluation stage. See the [official upload/processing guide](https://dependencytrack.github.io/docs/next/guides/user/uploading-boms/).

A successful BOM upload is not proof that Dependency-Track completed asynchronous analysis. Confirm BOM processing and policy findings in the Dependency-Track UI before approving a release.

## 8. Dependency-Track v5 considerations

This stack uses the v5.2.2 API/frontend and a separate PostgreSQL 16 database. It is not compatible with reusing the original v4.12.7 database/volume as-is. v4-to-v5 migration is a separate, version-specific offline migration activity; do not perform an in-place tag swap.

The API container port is 8080 (host mapping 8081:8080). The metrics management endpoint is expected on internal port 9000 with metrics enabled. Validate the exact configuration against the selected Dependency-Track release before using it in class.

## 9. Security and observability limitations

- Jenkins controller and agent do not mount the host Docker socket. Alloy accesses the Docker API through a private socket proxy. The proxy is still sensitive; it is not a complete security boundary.
- Vault dev mode is training-only: in-memory storage, privileged root bootstrap token and no production HA/TLS design.
- Loki is unauthenticated in this single-machine profile and only private-network reachable. Do not expose it directly to a shared network.
- Alloy regex redaction is best-effort, not DLP. Prevent secrets from entering logs at source and test redaction with synthetic canaries.
- Prometheus rules detect scrape-target loss. No Alertmanager/contact-point delivery is configured in this package.
- Observability is not a release gate. Mandatory scanners and policy checks must be enforced in Jenkins independently.
- File-backed Compose secrets are local training convenience, not an enterprise secret manager.
- Image tags are version-pinned, not digest-pinned. The inbound-agent base uses a dated release tag rather than `latest`; resolve and commit immutable digests for every image after verifying them on the target platform.
- The agent Dockerfile downloads official, version-pinned scanner artifacts, but a hardened release process should verify upstream checksums/signatures and pin the final agent image digest.

## 10. Validation

```bash
bash scripts/validate-config.sh
bash scripts/verify-stack.sh
docker compose ps
docker compose logs --tail=100 jenkins vault dtrack-apiserver prometheus loki alloy grafana
```

Static validation does not prove runtime health, scanner correctness, audit delivery or security isolation. Use `ACCEPTANCE-CHECKLIST.md` for manual technical verification.

## Official references

- Jenkins controller isolation: https://www.jenkins.io/doc/book/security/controller-isolation/
- Jenkins inbound agent: https://github.com/jenkinsci/docker-agent
- Vault audit: https://developer.hashicorp.com/vault/docs/audit
- Vault telemetry: https://developer.hashicorp.com/vault/docs/internals/telemetry
- Semgrep: https://semgrep.dev/docs/
- Trivy: https://trivy.dev/latest/docs/
- Syft: https://github.com/anchore/syft
- Cosign: https://docs.sigstore.dev/cosign/
- Dependency-Track: https://docs.dependencytrack.org/
- Prometheus: https://prometheus.io/docs/
- Loki: https://grafana.com/docs/loki/latest/
- Grafana Alloy: https://grafana.com/docs/alloy/latest/

## Version baseline

See [`VERSION-MANIFEST.md`](VERSION-MANIFEST.md) for the selected tags and the digest-pinning procedure. The current inbound-agent base is pinned to a dated release tag (`3398.v6017b_7079644-1-jdk21`), not a floating `latest` tag. For a controlled delivery, replace all image tags with verified full digests after pulling for the target architecture.
