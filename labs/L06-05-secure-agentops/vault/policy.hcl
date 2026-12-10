# Least-privilege read access for the agent runtime.
path "secret/data/agent/*" {
  capabilities = ["read"]
}
