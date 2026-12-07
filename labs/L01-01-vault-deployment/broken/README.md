# L01-01 Broken Scenario — Vault Service Outage

Simulate an unreachable secrets service without deleting volumes or configuration:

```bash
cd labs/module-01-vault
docker compose stop vault
curl -i http://127.0.0.1:8200/v1/sys/health
```

Diagnose with `docker compose ps`, then recover:

```bash
docker compose start vault
docker compose up -d --wait
```
