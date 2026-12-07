-- Starter: this statement alone can fail when the generated role has table grants.
-- Complete the revocation sequence so privileges/dependencies are removed first.
DROP ROLE "{{name}}";
