from __future__ import annotations

import os
import sqlite3
import threading
import time
from dataclasses import dataclass
from typing import Any

import secrets as _secrets

from .gateway import Approval
from .policy import PolicyEngine

_SCHEMA = """
CREATE TABLE IF NOT EXISTS approvals (
    request_id TEXT PRIMARY KEY,
    requester_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    arguments TEXT NOT NULL,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    status TEXT NOT NULL,
    approver_id TEXT,
    used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL,
    message TEXT NOT NULL,
    tool_name TEXT,
    status TEXT NOT NULL,
    ts REAL NOT NULL
);
"""


class SqliteApprovalStore:
    """Durable approval store — requests survive an agent-api restart.

    Same contract as the in-memory ApprovalStore: bound to requester, tool
    and arguments; single-use; TTL enforced.
    """

    def __init__(self, db_path: str, ttl_seconds: int = 600):
        self.ttl_seconds = ttl_seconds
        self._lock = threading.RLock()
        self._db = sqlite3.connect(db_path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        with self._db:
            self._db.executescript(_SCHEMA)

    def _row_to_approval(self, row: sqlite3.Row | None) -> Approval | None:
        if row is None:
            return None
        import json

        return Approval(
            request_id=row["request_id"],
            requester_id=row["requester_id"],
            tool_name=row["tool_name"],
            arguments=json.loads(row["arguments"]),
            created_at=row["created_at"],
            expires_at=row["expires_at"],
            status=row["status"],
            approver_id=row["approver_id"],
            used=bool(row["used"]),
        )

    def _get(self, request_id: str) -> Approval | None:
        row = self._db.execute("SELECT * FROM approvals WHERE request_id = ?", (request_id,)).fetchone()
        return self._row_to_approval(row)

    def _save(self, item: Approval) -> None:
        import json

        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO approvals VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    item.request_id,
                    item.requester_id,
                    item.tool_name,
                    json.dumps(item.arguments, sort_keys=True),
                    item.created_at,
                    item.expires_at,
                    item.status,
                    item.approver_id,
                    1 if item.used else 0,
                ),
            )

    def create(self, requester_id: str, tool_name: str, arguments: dict[str, Any]) -> Approval:
        now = time.time()
        request_id = _secrets.token_urlsafe(18)
        item = Approval(request_id, requester_id, tool_name, dict(arguments), now, now + self.ttl_seconds)
        self._save(item)
        return item

    def approve(self, request_id: str, approver_id: str, policy: PolicyEngine) -> tuple[bool, str]:
        with self._lock:
            item = self._get(request_id)
            if not item:
                return False, "approval_request_not_found"
            if time.time() > item.expires_at:
                item.status = "expired"
                self._save(item)
                return False, "approval_expired"
            if item.status != "pending":
                return False, "approval_not_pending"
            if not policy.can_approve(approver_id):
                return False, "approver_role_required"
            if approver_id == item.requester_id:
                return False, "separation_of_duties_violation"
            item.status = "approved"
            item.approver_id = approver_id
            self._save(item)
            return True, "approved"

    def consume(self, request_id: str, requester_id: str, tool_name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
        with self._lock:
            item = self._get(request_id)
            if not item:
                return False, "approval_not_found"
            if time.time() > item.expires_at:
                item.status = "expired"
                self._save(item)
                return False, "approval_expired"
            if item.status != "approved" or item.used:
                return False, "approval_not_usable"
            if item.requester_id != requester_id or item.tool_name != tool_name or item.arguments != arguments:
                return False, "approval_binding_mismatch"
            item.used = True
            item.status = "consumed"
            self._save(item)
            return True, "approval_consumed"

    def close(self) -> None:
        self._db.close()


class RunMemory:
    """Durable per-actor run history — the agent's memory.

    Feeds the LLM planner's context (recent runs) and backs the
    `GET /agent/memory` endpoint so learners can inspect what the agent
    remembers.
    """

    def __init__(self, db_path: str, reranker: Any = None):
        self._lock = threading.Lock()
        self._reranker = reranker
        self._db = sqlite3.connect(db_path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        with self._db:
            self._db.executescript(_SCHEMA)

    def record(self, run_id: str, actor_id: str, message: str, tool_name: str | None, status: str) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?)",
                (run_id, actor_id, message[:500], tool_name, status, time.time()),
            )

    def recent(self, actor_id: str, limit: int = 20) -> list[dict[str, Any]]:
        rows = self._db.execute(
            "SELECT run_id, message, tool_name, status, ts FROM runs WHERE actor_id = ? ORDER BY ts DESC LIMIT ?",
            (actor_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]

    def context_lines(self, actor_id: str, query: str | None = None, limit: int = 5) -> list[str]:
        candidates = self.recent(actor_id, limit * 5 if self._reranker and query else limit)
        if self._reranker and query and len(candidates) > limit:
            order = self._reranker.rank(query, [r["message"] for r in candidates])
            if order is not None:
                candidates = [candidates[i] for i in order[:limit]]
            else:
                candidates = candidates[:limit]
        else:
            candidates = candidates[:limit]
        return [
            f"- asked '{r['message'][:80]}' -> tool={r['tool_name']} status={r['status']}"
            for r in candidates
        ]

    def close(self) -> None:
        self._db.close()


def build_approval_store(ttl_seconds: int = 600):
    """AGENT_STORE=sqlite gives durable approvals; `memory` keeps the volatile lab store."""
    from .gateway import ApprovalStore

    if os.getenv("AGENT_STORE", "memory").lower() == "sqlite":
        return SqliteApprovalStore(os.getenv("AGENT_DB_PATH", "agent.db"), ttl_seconds)
    return ApprovalStore(ttl_seconds)


def build_run_memory(reranker: Any = None) -> RunMemory | None:
    if os.getenv("AGENT_STORE", "memory").lower() == "sqlite":
        return RunMemory(os.getenv("AGENT_DB_PATH", "agent.db"), reranker=reranker)
    return None
