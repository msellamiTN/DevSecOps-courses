# The application can read exactly one KV v2 secret.
# KV v2 data reads use the /data/ API path.
path "secret/data/securebank/db" {
  capabilities = ["read"]
}
