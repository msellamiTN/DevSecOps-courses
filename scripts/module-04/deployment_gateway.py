#!/usr/bin/env python3
"""Transactional reference deployment gateway enforcing idempotency and fencing.

The gateway's SQLite transaction is the simulated deployment effect boundary.
A production adapter must map this transaction to the actual deployment control
plane (or a durable transactional inbox/outbox with equivalent guarantees).
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any


_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class DeploymentGateway:
    """Atomically enforce fencing, idempotency, deployment state and outbox."""

    def __init__(self, database: Path):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS gateway_resources (
                    resource TEXT PRIMARY KEY,
                    highest_fencing_token INTEGER NOT NULL CHECK(highest_fencing_token > 0),
                    deployment_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS gateway_operations (
                    idempotency_key TEXT PRIMARY KEY,
                    resource TEXT NOT NULL,
                    request_sha256 TEXT NOT NULL,
                    fencing_token INTEGER NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS deployment_outbox (
                    event_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    resource TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    delivered_at TEXT
                );
            """)

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 10000")
        db.execute("PRAGMA foreign_keys = ON")
        return _ClosingConnection(db)

    def apply(self, *, resource: str, idempotency_key: str,
              fencing_token: int, request: dict) -> dict:
        if not isinstance(resource, str) or not resource.strip():
            raise ValueError("resource is required")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        if type(fencing_token) is not int or fencing_token <= 0:
            raise ValueError("fencing_token must be a positive integer")
        if not isinstance(request, dict):
            raise ValueError("request must be an object")
        artifact_digest = request.get("artifact_digest")
        environment = request.get("environment")
        if not isinstance(artifact_digest, str) or not _DIGEST.fullmatch(artifact_digest):
            raise ValueError("request.artifact_digest must be a lowercase sha256 digest")
        if not isinstance(environment, str) or not environment.strip():
            raise ValueError("request.environment is required")
        request_hash = _digest(request)

        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT * FROM gateway_operations WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
            if prior:
                if prior["resource"] != resource or prior["request_sha256"] != request_hash:
                    raise ValueError("idempotency key reused with different request scope")
                # A committed operation is replayed even if the caller has since
                # recovered a newer lease. No second deployment effect is made.
                return {**json.loads(prior["response_json"]), "replayed": True}

            current = db.execute(
                "SELECT highest_fencing_token FROM gateway_resources WHERE resource=?",
                (resource,),
            ).fetchone()
            highest = current["highest_fencing_token"] if current else 0
            if fencing_token <= highest:
                raise RuntimeError("STALE_FENCING_TOKEN")

            deployment = {
                "resource": resource,
                "environment": environment,
                "artifact_digest": artifact_digest,
                "request_sha256": request_hash,
                "fencing_token": fencing_token,
                "status": "APPLIED",
            }
            response = {"state": "SUCCEEDED", "resource": resource,
                        "idempotency_key": idempotency_key,
                        "fencing_token": fencing_token, "deployment": deployment}
            event = {"type": "deployment.applied", "resource": resource,
                     "idempotency_key": idempotency_key,
                     "request_sha256": request_hash, "fencing_token": fencing_token,
                     "deployment": deployment}

            db.execute(
                "INSERT INTO gateway_resources(resource,highest_fencing_token,deployment_json) "
                "VALUES(?,?,?) ON CONFLICT(resource) DO UPDATE SET "
                "highest_fencing_token=excluded.highest_fencing_token,"
                "deployment_json=excluded.deployment_json,updated_at=CURRENT_TIMESTAMP",
                (resource, fencing_token, _canonical(deployment)),
            )
            db.execute(
                "INSERT INTO gateway_operations(idempotency_key,resource,request_sha256,"
                "fencing_token,response_json) VALUES(?,?,?,?,?)",
                (idempotency_key, resource, request_hash, fencing_token, _canonical(response)),
            )
            db.execute(
                "INSERT INTO deployment_outbox(event_id,idempotency_key,resource,event_json) "
                "VALUES(?,?,?,?)",
                ("deployment:" + idempotency_key, idempotency_key, resource, _canonical(event)),
            )
            return {**response, "replayed": False}

    def get_deployment(self, resource: str) -> dict:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM gateway_resources WHERE resource=?", (resource,)
            ).fetchone()
        if not row:
            return {"state": "UNKNOWN", "resource": resource}
        return {"state": "APPLIED", "resource": resource,
                "highest_fencing_token": row["highest_fencing_token"],
                "deployment": json.loads(row["deployment_json"])}

    def get_operation(self, idempotency_key: str) -> dict:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM gateway_operations WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
        if not row:
            return {"state": "UNKNOWN", "idempotency_key": idempotency_key}
        return json.loads(row["response_json"])

    def pending_outbox(self, limit: int = 100) -> list[dict]:
        if type(limit) is not int or limit < 1 or limit > 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connect() as db:
            rows = db.execute(
                "SELECT event_id,event_json FROM deployment_outbox "
                "WHERE delivered_at IS NULL ORDER BY rowid LIMIT ?", (limit,)
            ).fetchall()
        return [{"event_id": row["event_id"], "event": json.loads(row["event_json"])}
                for row in rows]

    def mark_outbox_delivered(self, event_id: str) -> bool:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute(
                "UPDATE deployment_outbox SET delivered_at=CURRENT_TIMESTAMP "
                "WHERE event_id=? AND delivered_at IS NULL", (event_id,)
            )
            return cursor.rowcount == 1


class _ClosingConnection:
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
