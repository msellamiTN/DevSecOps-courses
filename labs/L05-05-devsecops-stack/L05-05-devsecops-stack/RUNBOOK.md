# L05-05 — Operator Runbook

## Start

```bash
cp .env.example .env
# Edit .env with unique training values
bash scripts/validate-config.sh
docker compose config --quiet
docker compose build jenkins jenkins-agent
docker compose up -d jenkins vault dtrack-db dtrack-apiserver dtrack-frontend
# Complete Jenkins setup, then run the interactive Vault bootstrap:
bash scripts/bootstrap-lab.sh
# Create the inbound node and set JENKINS_AGENT_SECRET in .env:
docker compose --profile agent up -d jenkins-agent
# Start remaining services:
docker compose up -d
```

## Inspect

```bash
docker compose ps
docker compose logs --tail=100 jenkins
docker compose logs --tail=100 vault
docker compose logs --tail=100 dtrack-apiserver
docker compose logs --tail=100 prometheus loki alloy grafana
bash scripts/verify-stack.sh
```

## Verify metrics
- Prometheus: `http://127.0.0.1:9090/targets`
- Confirm jobs `jenkins`, `vault`, `dependency-track`, `prometheus`, and `loki` are UP.
- Verify a target outage triggers a relevant Prometheus alert rule.

## Rotate 24-hour Vault tokens
Re-run `scripts/bootstrap-lab.sh` after updating/rotating the training token. Update Jenkins credential `vault-lab-token` from `secrets/jenkins_vault_token` if it changes. The script also rewrites `secrets/vault_metrics_token` for Prometheus.

## Stop / preserve data

```bash
docker compose down
```

This preserves named volumes. Do not use `docker compose down -v` unless intentionally destroying Jenkins, Dependency-Track, Prometheus, Loki and Grafana state.

## Troubleshooting
| Symptom | First checks |
|---|---|
| Agent offline | Node name, agent secret, WebSocket setting, controller health, DNS name `jenkins` |
| Prometheus Jenkins target DOWN | Plugin installed, API token, account permissions, `/prometheus/` endpoint |
| Vault target DOWN | Token exists, TTL not expired, policy allows `sys/metrics`, Vault dev server healthy |
| Dependency-Track target DOWN | v5 API logs, metrics enabled, management port 9000, DB readiness |
| Alloy no logs | Docker proxy permissions, container discovery, Alloy logs, Loki readiness |
| SBOM upload fails | API key, API URL from agent network, project fields, API logs |
| Scanner fails on first run | Registry/database connectivity, CPU architecture, tool version and cache permissions |

## Incident response drill
1. Stop the affected pipeline and disable the compromised agent node.
2. Revoke exposed tokens and rotate impacted credentials.
3. Preserve Jenkins output, scanner reports, Vault audit events and relevant container logs.
4. Identify source commit, job ID, agent identity and artifact digest.
5. Rebuild from a trusted commit using a clean agent.
6. Re-run required security controls and verify the immutable artifact before release.
7. Document timeline, impact, cause, remediation and control improvements.
