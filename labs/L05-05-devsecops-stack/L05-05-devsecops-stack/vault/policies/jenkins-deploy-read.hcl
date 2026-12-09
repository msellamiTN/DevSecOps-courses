# Demonstration policy: Jenkins can read one KV v2 lab secret only.
path "secret/data/deploy/securebank" {
  capabilities = ["read"]
}
