-- Remove grants and owned objects in the current database before dropping the role.
DROP OWNED BY "{{name}}";
DROP ROLE "{{name}}";
