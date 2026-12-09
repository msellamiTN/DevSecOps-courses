# Observability overlay

See the archive-level `README.md` for prerequisites, setup, security limitations and validation instructions.

The Compose overlay is intended to be applied together with the existing base file:

```bash
docker compose \
  -f starter/docker-compose.yml \
  -f starter/observability/docker-compose.observability.yml \
  up -d
```
