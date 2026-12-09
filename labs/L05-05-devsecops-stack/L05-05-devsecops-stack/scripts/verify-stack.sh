#!/usr/bin/env bash
set -u
check() {
  local name="$1" url="$2"
  if curl -fsS --max-time 5 "$url" >/dev/null 2>&1; then
    printf 'PASS  %s\n' "$name"
  else
    printf 'FAIL  %s (%s)\n' "$name" "$url"
  fi
}
check "Jenkins login" "http://127.0.0.1:8080/login"
check "Vault health endpoint" "http://127.0.0.1:8200/v1/sys/health"
check "Dependency-Track frontend" "http://127.0.0.1:8082"
check "Prometheus readiness" "http://127.0.0.1:9090/-/ready"
check "Grafana health" "http://127.0.0.1:3000/api/health"
cat <<'MSG'
Notes:
- Dependency-Track API startup and BOM analysis must be checked separately.
- Prometheus Targets must be checked for scrape status, not just /-/ready.
- Loki is not published to the host; query it through Grafana.
- A green HTTP probe does not prove security controls or audit delivery.
MSG
