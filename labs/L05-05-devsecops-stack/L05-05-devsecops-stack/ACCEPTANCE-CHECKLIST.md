# L05-05 — Technical Acceptance Checklist

Mark only after verification in the target lab environment.

## Platform
- [ ] Compose configuration renders without errors.
- [ ] Jenkins controller starts and setup wizard is completed.
- [ ] Built-in Jenkins controller executors are zero.
- [ ] Inbound agent connects over WebSocket.
- [ ] Agent runs as a non-root identity.
- [ ] Neither controller nor agent mounts `/var/run/docker.sock`.
- [ ] PostgreSQL health check passes before Dependency-Track API startup.
- [ ] Dependency-Track API and frontend are reachable.

## Security controls
- [ ] Jenkins metrics account is non-administrator.
- [ ] Vault metrics token can read `sys/metrics` but cannot read application secrets.
- [ ] Jenkins Vault token can read only `secret/data/deploy/securebank`.
- [ ] Untrusted PR jobs have no deployment/signing credentials.
- [ ] Semgrep detects the vulnerable test fixture and accepts the parameterized query.
- [ ] Trivy scan executes and emits JSON evidence.
- [ ] Syft generates a CycloneDX SBOM.
- [ ] Dependency-Track confirms BOM processing, not just upload acceptance.
- [ ] Optional image verification checks the expected public key and immutable digest.

## Observability
- [ ] Prometheus scrape targets are UP.
- [ ] Grafana Prometheus and Loki datasources provision automatically.
- [ ] Alloy discovers expected containers through the private proxy.
- [ ] Synthetic canary redaction test passes and raw canary is absent from Loki.
- [ ] Vault audit device is enabled and records are retained.
- [ ] A simulated target outage fires the expected alert rule.

## Operational governance
- [ ] Secret files and `.env` are excluded from Git.
- [ ] Named volumes survive `docker compose down` and subsequent start.
- [ ] Backup and restore procedure is tested.
- [ ] Image tags are resolved to immutable digests before a cohort release.
- [ ] Limitations of Vault dev mode, static agent, Docker proxy, and local Loki are understood.
