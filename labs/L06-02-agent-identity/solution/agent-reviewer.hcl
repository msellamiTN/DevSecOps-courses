# Agent reviewer: read a single CI path — deny-by-default elsewhere.
path "secret/data/d2-app/ci" {
  capabilities = ["read"]
}
