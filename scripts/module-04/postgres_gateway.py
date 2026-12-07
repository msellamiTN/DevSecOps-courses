#!/usr/bin/env python3
"""PostgreSQL transactional fencing and promotion outbox reference backend.

Requires psycopg 3. The caller supplies a connection factory. The database
transaction atomically commits the resource fencing high-water mark, operation
receipt, and outbox event. External Kubernetes effects remain asynchronous and
must be guarded by an admission/effect receiver that validates the token.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Callable

_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _request_hash(request: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(request).encode("utf-8")).hexdigest()


class PostgresPromotionGateway:
    def __init__(self, connection_factory: Callable[[], Any]):
        if not callable(connection_factory):
            raise ValueError("POSTGRES_CONNECTION_FACTORY_REQUIRED")
        self.connection_factory = connection_factory

    @classmethod
    def from_dsn(cls, dsn: str) -> "PostgresPromotionGateway":
        if not isinstance(dsn, str) or not dsn.strip():
            raise ValueError("POSTGRES_DSN_REQUIRED")
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("PSYCOPG3_REQUIRED: install psycopg[binary]>=3") from exc
        return cls(lambda: psycopg.connect(dsn))

    @staticmethod
    def _validate(resource: str, idempotency_key: str, token: int,
                  request: dict[str, Any]) -> str:
        if not isinstance(resource, str) or not resource.strip():
            raise ValueError("RESOURCE_REQUIRED")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("IDEMPOTENCY_KEY_REQUIRED")
        if type(token) is not int or token <= 0:
            raise ValueError("FENCING_TOKEN_MUST_BE_POSITIVE_INTEGER")
        if not isinstance(request, dict):
            raise ValueError("REQUEST_MUST_BE_OBJECT")
        if not _DIGEST.fullmatch(str(request.get("artifact_digest", ""))):
            raise ValueError("ARTIFACT_DIGEST_INVALID")
        if not isinstance(request.get("environment"), str) or not request["environment"].strip():
            raise ValueError("ENVIRONMENT_REQUIRED")
        return _request_hash(request)

    def apply(self, *, resource: str, idempotency_key: str,
              fencing_token: int, request: dict[str, Any]) -> dict[str, Any]:
        request_hash = self._validate(resource, idempotency_key, fencing_token, request)
        db = self.connection_factory()
        try:
            with db.transaction():
                with db.cursor() as cur:
                    # Replay check precedes fencing: the original committed
                    # result remains recoverable after a leader transition.
                    cur.execute(
                        "SELECT resource, request_sha256, response_json "
                        "FROM promotion_operations WHERE idempotency_key=%s",
                        (idempotency_key,)
                    )
                    prior = cur.fetchone()
                    if prior:
                        prior_resource, prior_hash, prior_response = prior
                        if prior_resource != resource or prior_hash.strip() != request_hash:
                            raise ValueError("IDEMPOTENCY_KEY_SCOPE_MISMATCH")
                        response = (json.loads(prior_response)
                                    if isinstance(prior_response, str) else prior_response)
                        return {**response, "replayed": True}

                    cur.execute(
                        """INSERT INTO promotion_fencing(resource, highest_fencing_token)
                           VALUES (%s, 0) ON CONFLICT (resource) DO NOTHING""",
                        (resource,)
                    )
                    cur.execute(
                        "SELECT highest_fencing_token FROM promotion_fencing "
                        "WHERE resource=%s FOR UPDATE",
                        (resource,)
                    )
                    row = cur.fetchone()
                    highest = int(row[0])
                    if fencing_token <= highest:
                        raise RuntimeError("STALE_FENCING_TOKEN")

                    deployment = {
                        "resource": resource,
                        "environment": request["environment"],
                        "artifact_digest": request["artifact_digest"],
                        "request_sha256": request_hash,
                        "fencing_token": fencing_token,
                        "status": "ACCEPTED",
                    }
                    response = {
                        "state": "ACCEPTED",
                        "resource": resource,
                        "idempotency_key": idempotency_key,
                        "fencing_token": fencing_token,
                        "deployment": deployment,
                    }
                    event = {
                        "type": "promotion.effect.requested",
                        "resource": resource,
                        "idempotency_key": idempotency_key,
                        "request_sha256": request_hash,
                        "fencing_token": fencing_token,
                        "deployment": deployment,
                    }
                    cur.execute(
                        """UPDATE promotion_fencing
                           SET highest_fencing_token=%s, updated_at=now()
                           WHERE resource=%s""",
                        (fencing_token, resource)
                    )
                    cur.execute(
                        """INSERT INTO promotion_operations
                           (idempotency_key, resource, request_sha256,
                            fencing_token, response_json)
                           VALUES (%s, %s, %s, %s, %s::jsonb)""",
                        (idempotency_key, resource, request_hash, fencing_token,
                         _canonical(response))
                    )
                    cur.execute(
                        """INSERT INTO promotion_outbox
                           (event_id, idempotency_key, resource, event_json)
                           VALUES (%s, %s, %s, %s::jsonb)""",
                        ("promotion:" + idempotency_key, idempotency_key,
                         resource, _canonical(event))
                    )
                    return {**response, "replayed": False}
        finally:
            db.close()

    def highest_fencing_token(self, resource: str) -> int:
        if not isinstance(resource, str) or not resource.strip():
            raise ValueError("RESOURCE_REQUIRED")
        db = self.connection_factory()
        try:
            with db.cursor() as cur:
                cur.execute(
                    "SELECT highest_fencing_token FROM promotion_fencing WHERE resource=%s",
                    (resource,)
                )
                row = cur.fetchone()
                return int(row[0]) if row else 0
        finally:
            db.close()

    def pending_outbox(self, limit: int = 100) -> list[dict[str, Any]]:
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("OUTBOX_LIMIT_INVALID")
        db = self.connection_factory()
        try:
            with db.cursor() as cur:
                cur.execute(
                    """SELECT event_id, event_json FROM promotion_outbox
                       WHERE delivered_at IS NULL ORDER BY created_at LIMIT %s""",
                    (limit,)
                )
                rows = cur.fetchall()
                return [
                    {"event_id": row[0],
                     "event": json.loads(row[1]) if isinstance(row[1], str) else row[1]}
                    for row in rows
                ]
        finally:
            db.close()

    def mark_outbox_delivered(self, event_id: str) -> bool:
        db = self.connection_factory()
        try:
            with db.transaction():
                with db.cursor() as cur:
                    cur.execute(
                        """UPDATE promotion_outbox SET delivered_at=now()
                           WHERE event_id=%s AND delivered_at IS NULL""",
                        (event_id,)
                    )
                    return cur.rowcount == 1
        finally:
            db.close()
