-- PostgreSQL reference schema for Module 04 transactional fencing gateway.
-- Apply with a migration role; runtime role should receive only required DML.
CREATE TABLE IF NOT EXISTS promotion_fencing (
    resource TEXT PRIMARY KEY,
    highest_fencing_token BIGINT NOT NULL DEFAULT 0 CHECK (highest_fencing_token >= 0),
    request_uid TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS promotion_operations (
    idempotency_key TEXT PRIMARY KEY,
    resource TEXT NOT NULL,
    request_sha256 CHAR(64) NOT NULL,
    fencing_token BIGINT NOT NULL CHECK (fencing_token > 0),
    response_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS promotion_outbox (
    event_id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE REFERENCES promotion_operations(idempotency_key),
    resource TEXT NOT NULL,
    event_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    delivered_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS promotion_outbox_pending_idx
    ON promotion_outbox (created_at) WHERE delivered_at IS NULL;
