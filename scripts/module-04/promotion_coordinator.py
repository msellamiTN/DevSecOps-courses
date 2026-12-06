#!/usr/bin/env python3
"""SQLite reference coordinator for idempotent, fenced release-promotion claims.

This coordinates one local SQLite trust domain only. The external deployment
gateway MUST atomically enforce both the idempotency key and fencing token at
the side-effect boundary; this module cannot make a remote API transactional.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def _utc(value: datetime | None = None) -> datetime:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return current.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class PromotionCoordinator:
    """Allocate monotonic fencing tokens and persist idempotent operation state."""

    def __init__(self, database: Path):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS fence_counters (
                    resource TEXT PRIMARY KEY,
                    last_token INTEGER NOT NULL CHECK(last_token >= 0)
                );
                CREATE TABLE IF NOT EXISTS promotion_leases (
                    resource TEXT PRIMARY KEY,
                    owner TEXT NOT NULL,
                    fencing_token INTEGER NOT NULL,
                    expires_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS promotion_operations (
                    idempotency_key TEXT PRIMARY KEY,
                    resource TEXT NOT NULL,
                    request_sha256 TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    fencing_token INTEGER NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('IN_PROGRESS','SUCCEEDED','FAILED')),
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
            """)

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 10000")
        return _ClosingConnection(db)

    def acquire(self, *, resource: str, owner: str, idempotency_key: str,
                request: dict, ttl_seconds: int = 60,
                now: datetime | None = None) -> dict:
        if not all(isinstance(x, str) and x.strip()
                   for x in (resource, owner, idempotency_key)):
            raise ValueError("resource, owner and idempotency_key are required")
        if not isinstance(request, dict) or type(ttl_seconds) is not int or ttl_seconds <= 0:
            raise ValueError("request must be an object and ttl_seconds a positive integer")
        current = _utc(now)
        expires = current + timedelta(seconds=ttl_seconds)
        request_hash = hashlib.sha256(_canonical(request).encode("utf-8")).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT * FROM promotion_operations WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if prior and (prior["resource"] != resource or prior["request_sha256"] != request_hash):
                raise ValueError("idempotency key reused with different request scope")
            if prior and prior["state"] == "SUCCEEDED":
                return {**dict(prior), "replayed": True,
                        "result": json.loads(prior["result_json"])}

            lease = db.execute(
                "SELECT * FROM promotion_leases WHERE resource = ?", (resource,)
            ).fetchone()
            if lease and datetime.fromisoformat(lease["expires_at"]) > current:
                if (prior and prior["state"] == "IN_PROGRESS"
                        and lease["owner"] == owner
                        and prior["owner"] == owner
                        and lease["fencing_token"] == prior["fencing_token"]):
                    return {**dict(prior), "replayed": True, "expires_at": lease["expires_at"],
                            "result": None}
                raise RuntimeError("PROMOTION_LEASE_HELD")

            counter = db.execute(
                "SELECT last_token FROM fence_counters WHERE resource = ?", (resource,)
            ).fetchone()
            token = (counter["last_token"] if counter else 0) + 1
            db.execute(
                "INSERT INTO fence_counters(resource,last_token) VALUES(?,?) "
                "ON CONFLICT(resource) DO UPDATE SET last_token=excluded.last_token",
                (resource, token),
            )
            db.execute(
                "INSERT INTO promotion_leases(resource,owner,fencing_token,expires_at) "
                "VALUES(?,?,?,?) ON CONFLICT(resource) DO UPDATE SET "
                "owner=excluded.owner,fencing_token=excluded.fencing_token,expires_at=excluded.expires_at",
                (resource, owner, token, _iso(expires)),
            )
            if prior:
                # Recover the same logical operation after lease expiry. The
                # request hash remains fixed while the fencing token advances.
                db.execute(
                    "UPDATE promotion_operations SET owner=?,fencing_token=?,updated_at=? "
                    "WHERE idempotency_key=? AND state='IN_PROGRESS'",
                    (owner, token, _iso(current), idempotency_key),
                )
            else:
                db.execute(
                    "INSERT INTO promotion_operations VALUES(?,?,?,?,?,'IN_PROGRESS',NULL,?,?)",
                    (idempotency_key, resource, request_hash, owner, token,
                     _iso(current), _iso(current)),
                )
            return {"resource": resource, "owner": owner, "idempotency_key": idempotency_key,
                    "request_sha256": request_hash, "fencing_token": token,
                    "state": "IN_PROGRESS", "expires_at": _iso(expires), "replayed": False}

    def complete(self, *, resource: str, owner: str, idempotency_key: str,
                 fencing_token: int, result: dict,
                 now: datetime | None = None) -> dict:
        if not isinstance(result, dict) or type(fencing_token) is not int or fencing_token <= 0:
            raise ValueError("result object and positive fencing_token are required")
        current = _utc(now)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            operation = db.execute(
                "SELECT * FROM promotion_operations WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if not operation:
                raise ValueError("unknown idempotency key")
            if operation["state"] == "SUCCEEDED":
                return {"state": "SUCCEEDED", "replayed": True,
                        "result": json.loads(operation["result_json"])}
            lease = db.execute(
                "SELECT * FROM promotion_leases WHERE resource = ?", (resource,)
            ).fetchone()
            if (operation["resource"] != resource or operation["owner"] != owner
                    or operation["fencing_token"] != fencing_token
                    or not lease or lease["owner"] != owner
                    or lease["fencing_token"] != fencing_token
                    or datetime.fromisoformat(lease["expires_at"]) <= current):
                raise RuntimeError("STALE_OR_EXPIRED_FENCING_TOKEN")
            rendered = _canonical(result)
            db.execute(
                "UPDATE promotion_operations SET state='SUCCEEDED',result_json=?,updated_at=? "
                "WHERE idempotency_key=? AND state='IN_PROGRESS'",
                (rendered, _iso(current), idempotency_key),
            )
            db.execute(
                "DELETE FROM promotion_leases WHERE resource=? AND owner=? AND fencing_token=?",
                (resource, owner, fencing_token),
            )
            return {"state": "SUCCEEDED", "replayed": False, "result": result,
                    "fencing_token": fencing_token}

    def status(self, idempotency_key: str) -> dict:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM promotion_operations WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
        if not row:
            return {"state": "UNKNOWN", "idempotency_key": idempotency_key}
        value = dict(row)
        value["result"] = json.loads(value["result_json"]) if value["result_json"] else None
        return value


class _ClosingConnection:
    """Small context wrapper: commit/rollback and always close SQLite handles."""
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def __enter__(self):
        return self.connection

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type:
                self.connection.rollback()
            elif self.connection.in_transaction:
                self.connection.commit()
        finally:
            self.connection.close()
        return False
