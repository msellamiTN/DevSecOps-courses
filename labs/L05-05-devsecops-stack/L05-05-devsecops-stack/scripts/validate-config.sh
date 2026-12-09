#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 is required" >&2; exit 1; }
mkdir -p secrets
for secret_file in grafana_admin_password jenkins_metrics_token vault_metrics_token; do
  touch "secrets/$secret_file"
  chmod 600 "secrets/$secret_file"
done
python3 - <<'PY'
import json
from pathlib import Path
import yaml
root = Path('.')
compose = yaml.safe_load((root / 'compose.yaml').read_text())
assert 'services' in compose and 'jenkins' in compose['services']
assert 'vault' in compose['services'] and 'dtrack-apiserver' in compose['services']
controller = compose['services']['jenkins']
agent = compose['services']['jenkins-agent']
assert not any('/var/run/docker.sock' in str(v) for v in controller.get('volumes', [])), 'Jenkins controller must not mount Docker socket'
assert not any('/var/run/docker.sock' in str(v) for v in agent.get('volumes', [])), 'Jenkins agent must not mount Docker socket'
assert agent.get('profiles') == ['agent']
assert compose['services']['jenkins'].get('networks')
assert compose['services']['dtrack-apiserver']['ports'] == ['127.0.0.1:8081:8080']
assert compose['services']['dtrack-apiserver']['environment'].get('DT_METRICS_ENABLED') == 'true'
assert 'dtrack_data' in compose['services']['dtrack-db'].get('networks', [])
for file in [
    'prometheus/prometheus.yml',
    'prometheus/rules/platform-alerts.yml',
    'loki/loki-config.yml',
    'grafana/provisioning/datasources/datasources.yml',
    'grafana/provisioning/dashboards/dashboards.yml',
]:
    yaml.safe_load((root / file).read_text())
json.loads((root / 'grafana/provisioning/dashboards/json/platform-overview.json').read_text())
print('PASS: Compose, Prometheus, Loki, Grafana YAML and dashboard JSON parsed.')
PY
bash -n scripts/bootstrap-lab.sh
bash -n scripts/validate-config.sh
bash -n scripts/verify-stack.sh
if command -v docker >/dev/null 2>&1; then
  if [[ -f .env ]]; then docker compose config --quiet; echo "PASS: Docker Compose rendered configuration.";
  else echo "SKIP: Docker Compose render requires .env (copy .env.example first)."; fi
else
  echo "SKIP: Docker Compose CLI not available; runtime Compose validation not performed."
fi
echo "Static configuration validation passed."
