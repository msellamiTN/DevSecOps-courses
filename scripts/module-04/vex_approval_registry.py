#!/usr/bin/env python3
"""Append-only SQLite registry for Cosign-verified VEX approval assertions.

The registry is a reference implementation, not a production identity provider.
Call register_verified() only inside a trusted service after verify_approval()
has completed. Revocation actor identity must be authenticated by the service
front-end; CLI actor strings are training inputs, not proof of identity.
"""
from __future__ import annotations

import argparse
import hashlib
from contextlib import contextmanager
import json
import os
import re
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
import sys

_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(_REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPOSITORY_ROOT))
from typing import Any


GENESIS = "0" * 64


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ApprovalRegistry:
    def __init__(self, database: Path):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self):
        """Yield a transaction-scoped connection and always close its handle.

        sqlite3.Connection's built-in context manager commits/rolls back but
        does not close the connection. Explicit closure is required on Windows
        so temporary registries and backup/restore operations can release files.
        """
        connection = sqlite3.connect(self.database, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self):
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS approvals (
                    approval_id TEXT PRIMARY KEY,
                    artifact_digest TEXT NOT NULL,
                    vulnerability_id TEXT NOT NULL,
                    product_purl TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision = 'not_affected'),
                    justification TEXT NOT NULL,
                    ticket_ref TEXT NOT NULL,
                    approver_subject TEXT NOT NULL,
                    approver_role TEXT NOT NULL,
                    issued_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    policy_version TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    signer_identity TEXT NOT NULL,
                    oidc_issuer TEXT NOT NULL,
                    registered_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    approval_id TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS one_revocation_per_approval
                ON audit_events(approval_id) WHERE event_type = 'REVOKE';
                CREATE TRIGGER IF NOT EXISTS approvals_no_update
                BEFORE UPDATE ON approvals BEGIN
                    SELECT RAISE(ABORT, 'approval records are immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS approvals_no_delete
                BEFORE DELETE ON approvals BEGIN
                    SELECT RAISE(ABORT, 'approval records are immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS audit_no_update
                BEFORE UPDATE ON audit_events BEGIN
                    SELECT RAISE(ABORT, 'audit events are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS audit_no_delete
                BEFORE DELETE ON audit_events BEGIN
                    SELECT RAISE(ABORT, 'audit events are append-only');
                END;
            """)

    def _append_event(self, db, event_type: str, approval_id: str, details: dict):
        previous = db.execute(
            "SELECT event_hash FROM audit_events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous_hash = previous["event_hash"] if previous else GENESIS
        event = {
            "event_type": event_type,
            "approval_id": approval_id,
            "details": details,
        }
        event_json = canonical_json(event)
        event_hash = hashlib.sha256((previous_hash + event_json).encode("utf-8")).hexdigest()
        db.execute(
            """INSERT INTO audit_events
               (event_type, approval_id, event_json, previous_hash, event_hash, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (event_type, approval_id, event_json, previous_hash, event_hash, utc_now()),
        )

    def register_verified(self, evidence: dict) -> dict:
        """Persist verifier output; never accept serialized learner JSON here."""
        if not isinstance(evidence, dict) or evidence.get("verified") is not True:
            raise ValueError("only successful verifier output can be registered")
        approval = evidence.get("approval")
        signature = evidence.get("signature")
        if not isinstance(approval, dict) or not isinstance(signature, dict):
            raise ValueError("verified approval claims and signature evidence are required")
        required = (
            "approval_id", "artifact_digest", "vulnerability_id", "product_purl",
            "decision", "justification", "ticket_ref", "approver_subject",
            "approver_role", "issued_at", "expires_at", "policy_version",
        )
        if any(not isinstance(approval.get(field), str) or not approval[field].strip()
               for field in required):
            raise ValueError("verified approval claims are incomplete")
        if approval["decision"] != "not_affected":
            raise ValueError("only not_affected approvals can be registered")
        if signature.get("verified") is not True:
            raise ValueError("Cosign signature evidence is not verified")
        for field in ("signer_identity", "oidc_issuer", "payload_sha256"):
            if not isinstance(signature.get(field), str) or not signature[field].strip():
                raise ValueError(f"signature evidence is missing {field}")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", approval["artifact_digest"]):
            raise ValueError("artifact digest is malformed")
        if not re.fullmatch(r"[0-9a-f]{64}", signature["payload_sha256"]):
            raise ValueError("signed payload SHA-256 is malformed")
        registered_at = utc_now()
        with self._connect() as db:
            try:
                db.execute(
                    """INSERT INTO approvals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        approval["approval_id"], approval["artifact_digest"],
                        approval["vulnerability_id"], approval["product_purl"],
                        approval["decision"], approval["justification"],
                        approval["ticket_ref"], approval["approver_subject"],
                        approval["approver_role"], approval["issued_at"],
                        approval["expires_at"], approval["policy_version"],
                        signature["payload_sha256"], signature["signer_identity"],
                        signature["oidc_issuer"], registered_at,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("duplicate approval_id or invalid immutable approval record") from exc
            self._append_event(db, "REGISTER", approval["approval_id"], {
                "artifact_digest": approval["artifact_digest"],
                "vulnerability_id": approval["vulnerability_id"],
                "product_purl": approval["product_purl"],
                "payload_sha256": signature["payload_sha256"],
                "signer_identity": signature["signer_identity"],
            })
        return self.lookup(approval["approval_id"])

    def revoke(self, approval_id: str, actor_subject: str, reason: str,
               revocation_ref: str) -> dict:
        if not all(isinstance(x, str) and x.strip()
                   for x in (approval_id, actor_subject, reason, revocation_ref)):
            raise ValueError("revocation requires approval_id, authenticated actor, reason and reference")
        try:
            with self._connect() as db:
                # Serialize revocation writers before the existence/replay check.
                db.execute("BEGIN IMMEDIATE")
                exists = db.execute(
                    "SELECT approval_id FROM approvals WHERE approval_id = ?", (approval_id,)
                ).fetchone()
                if not exists:
                    raise ValueError("cannot revoke an unknown approval_id")
                prior = db.execute(
                    "SELECT 1 FROM audit_events WHERE approval_id = ? AND event_type = 'REVOKE'",
                    (approval_id,),
                ).fetchone()
                if prior:
                    raise ValueError("approval is already revoked")
                self._append_event(db, "REVOKE", approval_id, {
                    "actor_subject": actor_subject,
                    "reason": reason,
                    "revocation_ref": revocation_ref,
                })
        except sqlite3.IntegrityError as exc:
            # The partial unique index is the concurrency-safe arbiter when
            # multiple revokers race after observing no prior REVOKE event.
            raise ValueError("approval is already revoked") from exc
        return self.lookup(approval_id)

    def lookup(self, approval_id: str, now: datetime | None = None) -> dict:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM approvals WHERE approval_id = ?", (approval_id,)
            ).fetchone()
            if not row:
                return {"status": "UNKNOWN", "approval_id": approval_id}
            revoked = db.execute(
                "SELECT event_json, created_at FROM audit_events "
                "WHERE approval_id = ? AND event_type = 'REVOKE' ORDER BY sequence DESC LIMIT 1",
                (approval_id,),
            ).fetchone()
            record = dict(row)
            if revoked:
                record.update({"status": "REVOKED", "revocation": json.loads(revoked["event_json"]),
                               "revoked_at": revoked["created_at"]})
                return record
            current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
            try:
                expiry = datetime.fromisoformat(record["expires_at"].replace("Z", "+00:00"))
                if expiry.tzinfo is None:
                    raise ValueError("expiry timestamp lacks timezone")
            except (TypeError, ValueError):
                record["status"] = "INVALID"
                return record
            record["status"] = "ACTIVE" if expiry.astimezone(timezone.utc) > current else "EXPIRED"
            return record

    def verify_audit_chain(self) -> dict:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM audit_events ORDER BY sequence").fetchall()
        previous = GENESIS
        for row in rows:
            event = json.loads(row["event_json"])
            expected = hashlib.sha256(
                (previous + canonical_json(event)).encode("utf-8")
            ).hexdigest()
            if row["previous_hash"] != previous or row["event_hash"] != expected:
                return {"valid": False, "sequence": row["sequence"], "event_count": len(rows)}
            previous = row["event_hash"]
        return {"valid": True, "event_count": len(rows), "head_hash": previous}

    def events(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM audit_events ORDER BY sequence").fetchall()
        return [dict(row) for row in rows]



def create_audit_checkpoint(registry: ApprovalRegistry, output: Path) -> dict:
    """Create a one-time checkpoint for storage outside the registry trust domain.

    The caller must place this file in authenticated, immutable/WORM storage.
    A checkpoint kept beside a writable SQLite database does not anchor it.
    """
    audit = registry.verify_audit_chain()
    if not audit.get("valid"):
        raise ValueError("cannot checkpoint an invalid audit chain")
    checkpoint = {
        "schema_version": 1,
        "event_count": audit["event_count"],
        "head_hash": audit["head_hash"],
        "created_at": utc_now(),
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents accidental replacement of a previously
    # anchored checkpoint through this CLI.
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(canonical_json(checkpoint) + "\n")
    return checkpoint


def verify_audit_checkpoint(registry: ApprovalRegistry, checkpoint_path: Path) -> dict:
    """Compare the live chain with a checkpoint retrieved from trusted storage."""
    try:
        checkpoint = json.loads(Path(checkpoint_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"valid": False, "reason": "CHECKPOINT_UNAVAILABLE_OR_INVALID",
                "error": type(exc).__name__}
    if (not isinstance(checkpoint, dict)
            or set(checkpoint) != {"schema_version", "event_count", "head_hash", "created_at"}
            or checkpoint.get("schema_version") != 1
            or type(checkpoint.get("event_count")) is not int
            or checkpoint["event_count"] < 0
            or not isinstance(checkpoint.get("head_hash"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", checkpoint["head_hash"])
            or not isinstance(checkpoint.get("created_at"), str)):
        return {"valid": False, "reason": "CHECKPOINT_SCHEMA_INVALID"}
    audit = registry.verify_audit_chain()
    if not audit.get("valid"):
        return {"valid": False, "reason": "AUDIT_CHAIN_INVALID", "audit": audit}
    matches = (audit["event_count"] == checkpoint["event_count"]
               and audit["head_hash"] == checkpoint["head_hash"])
    return {"valid": matches,
            "reason": "CHECKPOINT_MATCH" if matches else "CHECKPOINT_MISMATCH",
            "checkpoint_event_count": checkpoint["event_count"],
            "current_event_count": audit["event_count"],
            "checkpoint_head_hash": checkpoint["head_hash"],
            "current_head_hash": audit["head_hash"]}


def backup_registry(registry: ApprovalRegistry, output: Path) -> dict:
    """Create a consistent SQLite backup without overwriting an existing file."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    source = sqlite3.connect(registry.database, timeout=10)
    destination = sqlite3.connect(output, timeout=10)
    try:
        source.backup(destination)
        integrity = destination.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise ValueError(f"backup integrity check failed: {integrity}")
    except Exception:
        destination.close()
        source.close()
        output.unlink(missing_ok=True)
        raise
    finally:
        try:
            destination.close()
        except sqlite3.Error:
            pass
        source.close()
    backup_registry = ApprovalRegistry(output)
    audit = backup_registry.verify_audit_chain()
    if not audit.get("valid"):
        output.unlink(missing_ok=True)
        raise ValueError("backup audit chain is invalid")
    return {"created": True, "path": str(output), **audit}


def restore_registry_backup(backup: Path, database: Path, checkpoint: Path) -> dict:
    """Validate a backup against an external anchor, then atomically install it.

    The target registry must be quiesced: callers must stop writers/readers and
    close all SQLite handles before restore. The checkpoint must come from
    authenticated storage outside both database failure domains.
    """
    backup = Path(backup)
    database = Path(database)
    checkpoint = Path(checkpoint)
    if not backup.is_file():
        return {"restored": False, "reason": "BACKUP_UNAVAILABLE"}
    database.parent.mkdir(parents=True, exist_ok=True)
    fd, staging_name = tempfile.mkstemp(
        prefix=f".{database.name}.restore-", suffix=".sqlite", dir=database.parent
    )
    os.close(fd)
    staging = Path(staging_name)
    try:
        source = sqlite3.connect(f"file:{backup.resolve().as_posix()}?mode=ro", uri=True)
        destination = sqlite3.connect(staging)
        try:
            source.backup(destination)
            integrity = destination.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                return {"restored": False, "reason": "BACKUP_INTEGRITY_INVALID"}
        finally:
            destination.close()
            source.close()
        candidate = ApprovalRegistry(staging)
        anchor = verify_audit_checkpoint(candidate, checkpoint)
        if not anchor.get("valid"):
            return {"restored": False, "reason": "BACKUP_CHECKPOINT_MISMATCH",
                    "checkpoint": anchor}
        os.replace(staging, database)
        return {"restored": True, "reason": "RESTORE_VERIFIED",
                "event_count": anchor["current_event_count"],
                "head_hash": anchor["current_head_hash"]}
    except (OSError, sqlite3.Error, ValueError) as exc:
        return {"restored": False, "reason": "RESTORE_FAILED",
                "error": type(exc).__name__}
    finally:
        staging.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    register = sub.add_parser("register")
    register.add_argument("--database", required=True, type=Path)
    register.add_argument("--payload", required=True, type=Path)
    register.add_argument("--bundle", required=True, type=Path)
    register.add_argument("--vex-document", required=True, type=Path)
    register.add_argument("--trust-policy", required=True, type=Path)
    register.add_argument("--artifact-digest", required=True)
    revoke = sub.add_parser("revoke")
    revoke.add_argument("--database", required=True, type=Path)
    revoke.add_argument("--approval-id", required=True)
    revoke.add_argument("--actor-subject", required=True)
    revoke.add_argument("--reason", required=True)
    revoke.add_argument("--revocation-ref", required=True)
    status = sub.add_parser("status")
    status.add_argument("--database", required=True, type=Path)
    status.add_argument("--approval-id", required=True)
    audit = sub.add_parser("verify-audit")
    audit.add_argument("--database", required=True, type=Path)
    checkpoint = sub.add_parser("create-checkpoint")
    checkpoint.add_argument("--database", required=True, type=Path)
    checkpoint.add_argument("--output", required=True, type=Path)
    verify_checkpoint = sub.add_parser("verify-checkpoint")
    verify_checkpoint.add_argument("--database", required=True, type=Path)
    verify_checkpoint.add_argument("--checkpoint", required=True, type=Path)
    backup = sub.add_parser("backup")
    backup.add_argument("--database", required=True, type=Path)
    backup.add_argument("--output", required=True, type=Path)
    restore = sub.add_parser("restore")
    restore.add_argument("--database", required=True, type=Path)
    restore.add_argument("--backup", required=True, type=Path)
    restore.add_argument("--checkpoint", required=True, type=Path)
    args = parser.parse_args()
    try:
        # Restore must validate the candidate before opening or initializing the
        # target database; a rejected backup must not mutate the live target.
        if args.command == "restore":
            result = restore_registry_backup(args.backup, args.database, args.checkpoint)
            if not result["restored"]:
                print(json.dumps(result, indent=2))
                return 1
        else:
            registry = ApprovalRegistry(args.database)
            if args.command == "register":
                from scripts.module_04_vex_signature_verify import verify_approval
                evidence = verify_approval(
                    args.payload, args.bundle, args.vex_document,
                    args.trust_policy, args.artifact_digest,
                )
                result = registry.register_verified(evidence)
            elif args.command == "revoke":
                result = registry.revoke(args.approval_id, args.actor_subject,
                                         args.reason, args.revocation_ref)
            elif args.command == "status":
                result = registry.lookup(args.approval_id)
            elif args.command == "create-checkpoint":
                result = create_audit_checkpoint(registry, args.output)
            elif args.command == "backup":
                result = backup_registry(registry, args.output)
            elif args.command == "verify-checkpoint":
                result = verify_audit_checkpoint(registry, args.checkpoint)
                if not result["valid"]:
                    print(json.dumps(result, indent=2))
                    return 1
            else:
                result = registry.verify_audit_chain()
                if not result["valid"]:
                    print(json.dumps(result, indent=2))
                    return 1
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(2, f"ERROR: approval registry: {exc}\\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
