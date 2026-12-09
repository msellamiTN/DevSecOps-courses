# L05-05 — Data2AI Observability Bundle (Implementation 02B)

**Purpose:** add a local observability plane to the L05-05 Jenkins DevSecOps lab: Prometheus metrics, Loki log storage, Grafana dashboards, and Grafana Alloy Docker-log collection.

> **Scope:** this ZIP contains the observability overlay and its configuration. It is not the complete DevSecOps course repository and does not include your original `Dockerfile.jenkins`, Jenkins initialization Groovy scripts, Jenkinsfile, or base `starter/docker-compose.yml`.

## Package contents

```text
starter/observability/
├── docker-compose.observability.yml
├── prometheus/
│   ├── prometheus.yml
│   └── rules/platform-alerts.yml
├── loki/loki-config.yml
├── alloy/config.alloy
├── grafana/provisioning/
│   ├── datasources/datasources.yml
│   └── dashboards/
│       ├── dashboards.yml
│       └── json/platform-overview.json
├── scripts/
│   ├── bootstrap-observability-secrets.sh
│   └── validate-observability.sh
└── secrets/.gitkeep
```

## 1. Prerequisites and assumptions

This overlay assumes the course repository already contains `starter/docker-compose.yml` with service names:

- `jenkins`
- `vault`
- `dtrack-apiserver`

It also assumes the Dependency-Track service has been migrated to the v5 configuration described in Implementation 01, with its management endpoint available on container port `9000`. The overlay enables `DT_METRICS_ENABLED=true` and scrapes `/metrics` on that endpoint.

**Do not apply this overlay unchanged to the original Dependency-Track 4.12.7 Compose definition.** First complete the v5 migration/configuration correction, or disable the Dependency-Track scrape job until the base service is corrected.

Other prerequisites:

- Docker Engine and Docker Compose v2.
- The original base Compose file and its required `.env` values.
- Jenkins Prometheus Metrics plugin installed.
- A dedicated Jenkins service account for metrics scraping.
- Vault running and reachable inside the Compose project.
- The base Dependency-Track API and Vault services attached to the Compose `default` network. The overlay additionally attaches them to the private `observability` network.

The version tags used here are the versions selected for this training bundle: Prometheus `3.13.7`, Grafana OSS `13.4.0`, Loki `3.7.0`, Alloy `1.22.0`, Node Exporter `1.13.1`, and cAdvisor `0.61.1`. Prometheus `3.13.7` was released on December 9, 2026, and Grafana `13.4.0` on December 8, 2026. Before a controlled classroom release, pull and test these images for the target CPU architecture, record their immutable registry digests, and pin those digests in the Compose file. Tags alone are not an immutable deployment identity. [Prometheus releases](https://github.com/prometheus/prometheus/releases) · [Grafana 13.4.0](https://grafana.com/grafana/download/13.4.0).

## 2. Copy the bundle into the course repository

Extract the ZIP at the root of your course repository so that its `starter/observability` directory merges with your existing `starter/` directory. Do not overwrite the existing base `starter/docker-compose.yml`.

## 3. Configure Jenkins metrics

1. Install the Jenkins Prometheus Metrics plugin using your approved Jenkins plugin-management process.
2. Create a dedicated non-administrator account named `prometheus-metrics`.
3. Grant only the read permission required by your Jenkins authorization strategy to access the metrics endpoint.
4. Generate an API token for this account.
5. Keep the token out of Git and place it in `starter/observability/secrets/jenkins_metrics_token`.

Prometheus scrapes `http://jenkins:8080/prometheus/` using HTTP Basic authentication with username `prometheus-metrics` and the token file as the password.

## 4. Bootstrap local secret files

Start the base Vault service first using your existing lab configuration. Then run the helper from the repository root:

```bash
bash starter/observability/scripts/bootstrap-observability-secrets.sh
```

The helper requires `openssl`, `jq`, and the Docker CLI.

The helper:

- Generates a random Grafana admin password if the file does not exist.
- Prompts for the Jenkins metrics API token if its file does not exist.
- Prompts for the current Vault dev/root token only to create a dedicated `prometheus-metrics` policy and a 24-hour scoped token.
- Writes secret files with restrictive permissions.

Retrieve the generated Grafana password using an approved local secret-handling method. Do not print it into shared training logs. Recreate/renew the Vault metrics token before it expires.

The Grafana administrator password is a local Docker Compose secret file. This is suitable for a single-machine training exercise, not a substitute for a production secret manager.

To enable the Vault audit device for the isolated lab, run `bash starter/observability/scripts/enable-vault-audit.sh`. It sends audit output to the Vault container stdout for Alloy collection. Confirm that audit records are appropriately sanitized and retained. For a hardened deployment, write audit records to a separately protected durable destination instead.

## 5. Validate and start

From the repository root:

```bash
bash starter/observability/scripts/validate-observability.sh
```

The script checks that the base and overlay files exist, that required secret files are non-empty, and that Docker Compose can render the combined configuration. It does **not** validate service health or prove the correctness of application-level integration.

Start the stack:

```bash
docker compose \
  -f starter/docker-compose.yml \
  -f starter/observability/docker-compose.observability.yml \
  up -d
```

Check service status and logs:

```bash
docker compose \
  -f starter/docker-compose.yml \
  -f starter/observability/docker-compose.observability.yml \
  ps

docker logs data2ai-prometheus
docker logs data2ai-loki
docker logs data2ai-alloy
docker logs data2ai-grafana
```

Local interfaces:

- Prometheus: http://127.0.0.1:9090
- Grafana: http://127.0.0.1:3000

Loki is intentionally not published to the host. Grafana reaches it over the private Compose network.

## 6. Optional Linux host metrics

Node Exporter and cAdvisor are included under the `linux-host` Compose profile. They are not started by the default command. On a supported Linux Docker host:

```bash
docker compose \
  -f starter/docker-compose.yml \
  -f starter/observability/docker-compose.observability.yml \
  --profile linux-host up -d
```

To scrape these services, add the following jobs to `prometheus/prometheus.yml`:

```yaml
  - job_name: node-exporter
    static_configs:
      - targets: ["node-exporter:9100"]

  - job_name: cadvisor
    static_configs:
      - targets: ["cadvisor:8080"]
```

**Docker Desktop on Windows/macOS:** the Linux host mounts used by Node Exporter and cAdvisor do not automatically represent the physical Windows/macOS host. Treat these services as Linux-host-only and validate the actual metrics source. For Windows host telemetry, use Windows Exporter on the Windows host and adapt the scrape target accordingly.

## 7. Security design notes and limitations

### Docker socket proxy

Alloy does not mount `/var/run/docker.sock` directly. It connects to a private `docker-socket-proxy` service with container inspection/logging enabled and POST operations disabled. The proxy still has access to a sensitive Docker API. A read-only bind mount of a Unix socket is **not** a security boundary by itself. Keep the proxy private, review its allowed API sections, pin its image digest, and do not publish port `2375`.

### Log redaction

The Alloy regex stages are best-effort masking for common key/value secret patterns. They are not a complete DLP mechanism and can be bypassed by multiline logs, structured payloads, alternate encodings, or unexpected formats. The primary control is to never log secrets. Test sanitization with synthetic canary values and independently verify that raw canaries do not appear in Loki.

### Loki authentication and storage

This single-node lab uses Loki with `auth_enabled: false` and local filesystem storage. Loki is not exposed on a host port and is reachable only on the private observability network. This is not an enterprise multi-tenant or production configuration. Use an authenticated gateway, TLS, appropriate object storage, access controls, backups, and retention governance for shared environments.

### Vault audit

Vault metrics and Vault audit records are different signals. The metrics token is restricted to `sys/metrics`; it does not enable audit logging. Enable a Vault audit device separately and ensure records are delivered to a protected, durable destination. If sending Vault audit output to container stdout for the lab, validate its format and sanitization first. Do not assume the generic Docker log redaction rules provide complete Vault audit protection.

### Alerts

Prometheus evaluates the included availability rules. This package does not include Alertmanager or a notification receiver. Rules will appear in Prometheus, but external notifications are not delivered until Alertmanager or Grafana alert contact points are configured.

### Security enforcement

Observability is not a security gate. A missing metric or a green dashboard does not prove that a scan ran, an artifact was signed, or a deployment is safe. The Jenkins pipeline must independently enforce mandatory scanner execution, policy decisions, image digest verification, and evidence archival.

## 8. First validation checklist

- [ ] Compose config renders successfully with the base and overlay files.
- [ ] Prometheus `Status > Targets` shows the expected targets as `UP`.
- [ ] Jenkins metrics are scraped using the dedicated metrics identity.
- [ ] Dependency-Track `/metrics` responds on its internal management endpoint.
- [ ] Vault metrics are accessible using the scoped token, not the root token.
- [ ] Alloy discovers the intended containers and forwards logs to Loki.
- [ ] A synthetic secret canary is redacted and its raw value is absent from Loki.
- [ ] Grafana provisions Prometheus and Loki datasources.
- [ ] The Data2AI Platform Overview dashboard loads.
- [ ] A deliberate target outage causes the Prometheus availability alert to fire.

## 9. Official documentation

- Prometheus: <https://prometheus.io/docs/prometheus/latest/configuration/configuration/>
- Grafana provisioning: <https://grafana.com/docs/grafana/latest/administration/provisioning/>
- Loki configuration: <https://grafana.com/docs/loki/latest/configure/>
- Grafana Alloy: <https://grafana.com/docs/alloy/latest/>
- Vault audit devices: <https://developer.hashicorp.com/vault/docs/audit>
- Vault telemetry: <https://developer.hashicorp.com/vault/docs/internals/telemetry>
- Docker socket proxy: <https://github.com/Tecnativa/docker-socket-proxy>
- Dependency-Track: <https://docs.dependencytrack.org/>
