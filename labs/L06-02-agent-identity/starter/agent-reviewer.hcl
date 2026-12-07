# Agent policy — TOO BROAD: tighten to one read-only path.
path "secret/data/d2-app/*" {
  capabilities = ["read", "list"]
}
path "sys/*" {
  capabilities = ["read"]
}
