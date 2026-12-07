-- creation_statements for the Vault database role — complete the templating.
CREATE ROLE "{{name}}" WITH LOGIN PASSWORD '{{password}}';
GRANT SELECT ON accounts TO "{{name}}";
