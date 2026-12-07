-- Vault substitutes name, password and expiration when issuing a lease.
CREATE ROLE "{{name}}" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}';
GRANT SELECT ON TABLE accounts TO "{{name}}";
