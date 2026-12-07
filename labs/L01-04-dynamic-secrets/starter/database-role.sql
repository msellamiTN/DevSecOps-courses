-- Vault database-role creation_statements starter.
-- Complete the role so PostgreSQL enforces the Vault lease expiration itself.
CREATE ROLE "{{name}}" WITH LOGIN PASSWORD '{{password}}';
GRANT SELECT ON TABLE accounts TO "{{name}}";
