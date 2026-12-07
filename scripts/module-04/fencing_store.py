#!/usr/bin/env python3
"""Durable resource-scoped fencing-token store.

SQLite reference implementation for one host / one shared-writer domain.
It is not a multi-region consensus system. For multiple controller hosts,
replace this backend with a strongly consistent transactional database.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path


class FencingStore:
    def __init__(self, database: str | os.PathLike[str], timeout: float = 10.0):
        self.database = str(database)
        self.timeout = timeout
        if self.database == ":memory:":
            raise ValueError("FENCING_STORE_REQUIRES_DURABLE_DATABASE")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS resource_fencing (
                    resource TEXT PRIMARY KEY,
                    highest_token INTEGER NOT NULL CHECK(highest_token > 0),
                    request_uid TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
        finally:
            connection.close()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=self.timeout,
                                     isolation_level=None)
        connection.execute(f"PRAGMA busy_timeout = {int(self.timeout * 1000)}")
        return connection

    def highest_fencing_token(self, resource: str) -> int:
        if not isinstance(resource, str) or not resource.strip():
            raise ValueError("FENCING_RESOURCE_INVALID")
        connection = self._connect()
        try:
            row = connection.execute(
                "SELECT highest_token FROM resource_fencing WHERE resource = ?",
                (resource,)
            ).fetchone()
            return int(row[0]) if row else 0
        finally:
            connection.close()

    def accept_fencing_token(self, resource: str, token: int,
                             request_uid: str) -> bool:
        if not isinstance(resource, str) or not resource.strip():
            raise ValueError("FENCING_RESOURCE_INVALID")
        if not isinstance(token, int) or isinstance(token, bool) or token <= 0:
            raise ValueError("FENCING_TOKEN_INVALID")
        if not isinstance(request_uid, str) or not request_uid.strip():
            raise ValueError("FENCING_REQUEST_UID_INVALID")

        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT highest_token, request_uid FROM resource_fencing WHERE resource = ?",
                (resource,)
            ).fetchone()
            if row is None:
                connection.execute(
                    "INSERT INTO resource_fencing(resource, highest_token, request_uid) VALUES (?, ?, ?)",
                    (resource, token, request_uid)
                )
                connection.commit()
                return True
            highest, accepted_uid = int(row[0]), str(row[1])
            if token > highest:
                connection.execute(
                    """UPDATE resource_fencing
                       SET highest_token = ?, request_uid = ?, updated_at = CURRENT_TIMESTAMP
                       WHERE resource = ?""",
                    (token, request_uid, resource)
                )
                connection.commit()
                return True
            connection.commit()
            return token == highest and request_uid == accepted_uid
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
