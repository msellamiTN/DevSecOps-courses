-- T17: durable idempotency receipts for effects applied to Kubernetes.
-- Apply after 001_schema.sql using the controlled migration identity.
CREATE TABLE IF NOT EXISTS promotion_effects (
    idempotency_key TEXT PRIMARY KEY
        REFERENCES promotion_operations(idempotency_key),
    resource TEXT NOT NULL,
    request_sha256 CHAR(64) NOT NULL,
    fencing_token BIGINT NOT NULL CHECK (fencing_token > 0),
    effect_json JSONB NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
