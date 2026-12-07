-- Demo schema the dynamic role may read.
CREATE TABLE IF NOT EXISTS accounts (
    id serial PRIMARY KEY,
    owner text NOT NULL,
    balance numeric(12,2) NOT NULL DEFAULT 0
);
INSERT INTO accounts (owner, balance) VALUES ('alice', 1200.00), ('bob', 300.50)
ON CONFLICT DO NOTHING;
