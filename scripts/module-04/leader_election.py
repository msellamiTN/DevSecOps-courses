#!/usr/bin/env python3
"""Kubernetes Lease-based controller leadership primitive.

This module provides optimistic-concurrency Lease acquisition/renewal. It is
not a distributed fencing store and must not be used as the sole protection
for deployment side effects.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("LEASE_TIME_MUST_BE_TIMEZONE_AWARE")
    return value.astimezone(timezone.utc)


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return _utc(value)
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return _utc(parsed)


def _rfc3339(value: datetime) -> str:
    return _utc(value).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _status(exc: Exception) -> int | None:
    return getattr(exc, "status", None)


@dataclass(frozen=True)
class LeaseLeadership:
    is_leader: bool
    holder_identity: str | None
    lease_transitions: int
    resource_version: str | None = None


class KubernetesLeaseCoordinator:
    """CAS-based coordination.k8s.io/v1 Lease client.

    The caller must invoke acquire_or_renew at a cadence comfortably below
    lease_duration_seconds and stop work immediately when it returns False.
    A new leader should pass a distinct, stable process identity.
    """

    API_GROUP = "coordination.k8s.io"
    API_VERSION = "v1"

    def __init__(self, coordination_api: Any, namespace: str,
                 lease_name: str, identity: str,
                 lease_duration_seconds: int = 15,
                 clock: Callable[[], datetime] | None = None):
        if not namespace or not lease_name or not identity:
            raise ValueError("LEASE_NAMESPACE_NAME_AND_IDENTITY_REQUIRED")
        if lease_duration_seconds < 3:
            raise ValueError("LEASE_DURATION_MUST_BE_AT_LEAST_3_SECONDS")
        self.api = coordination_api
        self.namespace = namespace
        self.lease_name = lease_name
        self.identity = identity
        self.duration = lease_duration_seconds
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self._leadership = LeaseLeadership(False, None, 0, None)

    @property
    def leadership(self) -> LeaseLeadership:
        return self._leadership

    def _expired(self, spec: dict[str, Any], now: datetime) -> bool:
        renewed = _parse_time(spec.get("renewTime") or spec.get("acquireTime"))
        duration = int(spec.get("leaseDurationSeconds") or self.duration)
        return renewed is None or now >= renewed + timedelta(seconds=duration)

    def acquire_or_renew(self) -> bool:
        now = _utc(self.clock())
        try:
            lease = self.api.read_namespaced_lease(self.lease_name, self.namespace)
        except Exception as exc:
            if _status(exc) != 404:
                self._leadership = LeaseLeadership(False, None, 0, None)
                raise
            body = {
                "apiVersion": "coordination.k8s.io/v1",
                "kind": "Lease",
                "metadata": {"name": self.lease_name, "namespace": self.namespace},
                "spec": {
                    "holderIdentity": self.identity,
                    "leaseDurationSeconds": self.duration,
                    "acquireTime": _rfc3339(now),
                    "renewTime": _rfc3339(now),
                    "leaseTransitions": 0,
                },
            }
            try:
                created = self.api.create_namespaced_lease(self.namespace, body)
            except Exception as create_exc:
                if _status(create_exc) == 409:
                    self._leadership = LeaseLeadership(False, None, 0, None)
                    return False
                self._leadership = LeaseLeadership(False, None, 0, None)
                raise
            meta = getattr(created, "metadata", {}) or {}
            rv = meta.get("resourceVersion") if isinstance(meta, dict) else getattr(meta, "resource_version", None)
            self._leadership = LeaseLeadership(True, self.identity, 0, rv)
            return True

        spec = getattr(lease, "spec", {}) or {}
        meta = getattr(lease, "metadata", {}) or {}
        if not isinstance(spec, dict):
            spec = vars(spec)
        if not isinstance(meta, dict):
            meta = vars(meta)
        holder = spec.get("holderIdentity")
        transitions = int(spec.get("leaseTransitions") or 0)
        if holder not in (None, "", self.identity) and not self._expired(spec, now):
            self._leadership = LeaseLeadership(False, holder, transitions,
                                               meta.get("resourceVersion"))
            return False

        taking_over = holder not in (None, "", self.identity)
        updated_spec = dict(spec)
        updated_spec.update({
            "holderIdentity": self.identity,
            "leaseDurationSeconds": self.duration,
            "renewTime": _rfc3339(now),
            "acquireTime": _rfc3339(now) if taking_over or not spec.get("acquireTime")
                           else spec.get("acquireTime"),
            "leaseTransitions": transitions + (1 if taking_over else 0),
        })
        body = {
            "apiVersion": "coordination.k8s.io/v1",
            "kind": "Lease",
            "metadata": {
                "name": self.lease_name,
                "namespace": self.namespace,
                "resourceVersion": meta.get("resourceVersion"),
            },
            "spec": updated_spec,
        }
        try:
            saved = self.api.replace_namespaced_lease(
                self.lease_name, self.namespace, body
            )
        except Exception as exc:
            if _status(exc) == 409:
                self._leadership = LeaseLeadership(False, holder, transitions,
                                                   meta.get("resourceVersion"))
                return False
            self._leadership = LeaseLeadership(False, None, transitions, None)
            raise
        saved_meta = getattr(saved, "metadata", {}) or {}
        if not isinstance(saved_meta, dict):
            saved_meta = vars(saved_meta)
        self._leadership = LeaseLeadership(
            True, self.identity, updated_spec["leaseTransitions"],
            saved_meta.get("resourceVersion")
        )
        return True

    def release(self) -> bool:
        """Release only the Lease currently held by this identity."""
        try:
            lease = self.api.read_namespaced_lease(self.lease_name, self.namespace)
        except Exception as exc:
            self._leadership = LeaseLeadership(False, None, 0, None)
            if _status(exc) == 404:
                return False
            raise
        spec = getattr(lease, "spec", {}) or {}
        meta = getattr(lease, "metadata", {}) or {}
        if not isinstance(spec, dict):
            spec = vars(spec)
        if not isinstance(meta, dict):
            meta = vars(meta)
        if spec.get("holderIdentity") != self.identity:
            self._leadership = LeaseLeadership(False, spec.get("holderIdentity"),
                                               int(spec.get("leaseTransitions") or 0),
                                               meta.get("resourceVersion"))
            return False
        body = {
            "apiVersion": "coordination.k8s.io/v1",
            "kind": "Lease",
            "metadata": {"name": self.lease_name, "namespace": self.namespace,
                         "resourceVersion": meta.get("resourceVersion")},
            "spec": {**spec, "holderIdentity": None,
                     "renewTime": _rfc3339(_utc(self.clock()))},
        }
        try:
            self.api.replace_namespaced_lease(self.lease_name, self.namespace, body)
        except Exception as exc:
            self._leadership = LeaseLeadership(False, None, 0, None)
            if _status(exc) == 409:
                return False
            raise
        self._leadership = LeaseLeadership(False, None,
                                           int(spec.get("leaseTransitions") or 0),
                                           meta.get("resourceVersion"))
        return True
