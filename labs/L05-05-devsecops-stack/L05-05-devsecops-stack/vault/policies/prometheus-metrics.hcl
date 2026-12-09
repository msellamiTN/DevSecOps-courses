# Minimal policy for Prometheus Vault telemetry scraping.
path "sys/metrics" {
  capabilities = ["read"]
}
