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


def _get(obj: Any, camel: str, snake: str | None = None, default: Any = None) -> Any:
    snake = snake or camel
    if isinstance(obj, dict):
        return obj.get(camel, obj.get(snake, default))
    return getattr(obj, snake, getattr(obj, camel, default))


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
        renewed = _parse_time(_get(spec, "renewTime", "renew_time") or _get(spec, "acquireTime", "acquire_time"))
        duration = int(_get(spec, "leaseDurationSeconds", "lease_duration_seconds") or self.duration)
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
            meta = _get(created, "metadata", default={}) or {}
            rv = _get(meta, "resourceVersion", "resource_version")
            self._leadership = LeaseLeadership(True, self.identity, 0, rv)
            return True

        spec = _get(lease, "spec", default={}) or {}
        meta = _get(lease, "metadata", default={}) or {}
        holder = _get(spec, "holderIdentity", "holder_identity")
        transitions = int(_get(spec, "leaseTransitions", "lease_transitions", 0) or 0)
        if holder not in (None, "", self.identity) and not self._expired(spec, now):
            self._leadership = LeaseLeadership(False, holder, transitions,
                                               _get(meta, "resourceVersion", "resource_version"))
            return False

        taking_over = holder not in (None, "", self.identity)
        updated_spec = {
            "holderIdentity": holder,
            "leaseDurationSeconds": _get(spec, "leaseDurationSeconds", "lease_duration_seconds", self.duration),
            "acquireTime": _get(spec, "acquireTime", "acquire_time"),
            "renewTime": _get(spec, "renewTime", "renew_time"),
            "leaseTransitions": transitions,
        }
        updated_spec.update({
            "holderIdentity": self.identity,
            "leaseDurationSeconds": self.duration,
            "renewTime": _rfc3339(now),
            "acquireTime": _rfc3339(now) if taking_over or not _get(spec, "acquireTime", "acquire_time")
                           else _get(spec, "acquireTime", "acquire_time"),
            "leaseTransitions": transitions + (1 if taking_over else 0),
        })
        body = {
            "apiVersion": "coordination.k8s.io/v1",
            "kind": "Lease",
            "metadata": {
                "name": self.lease_name,
                "namespace": self.namespace,
                "resourceVersion": _get(meta, "resourceVersion", "resource_version"),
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
                                                   _get(meta, "resourceVersion", "resource_version"))
                return False
            self._leadership = LeaseLeadership(False, None, transitions, None)
            raise
        saved_meta = _get(saved, "metadata", default={}) or {}
        self._leadership = LeaseLeadership(
            True, self.identity, updated_spec["leaseTransitions"],
            _get(saved_meta, "resourceVersion", "resource_version")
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
        spec = _get(lease, "spec", default={}) or {}
        meta = _get(lease, "metadata", default={}) or {}
        if _get(spec, "holderIdentity", "holder_identity") != self.identity:
            self._leadership = LeaseLeadership(False, _get(spec, "holderIdentity", "holder_identity"),
                                               int(_get(spec, "leaseTransitions", "lease_transitions", 0) or 0),
                                               _get(meta, "resourceVersion", "resource_version"))
            return False
        body = {
            "apiVersion": "coordination.k8s.io/v1",
            "kind": "Lease",
            "metadata": {"name": self.lease_name, "namespace": self.namespace,
                         "resourceVersion": _get(meta, "resourceVersion", "resource_version")},
            "spec": {
                "holderIdentity": None,
                "leaseDurationSeconds": _get(spec, "leaseDurationSeconds", "lease_duration_seconds", self.duration),
                "acquireTime": _get(spec, "acquireTime", "acquire_time"),
                "renewTime": _rfc3339(_utc(self.clock())),
                "leaseTransitions": int(_get(spec, "leaseTransitions", "lease_transitions", 0) or 0),
            },
        }
        try:
            self.api.replace_namespaced_lease(self.lease_name, self.namespace, body)
        except Exception as exc:
            self._leadership = LeaseLeadership(False, None, 0, None)
            if _status(exc) == 409:
                return False
            raise
        self._leadership = LeaseLeadership(False, None,
                                           int(_get(spec, "leaseTransitions", "lease_transitions", 0) or 0),
                                           _get(meta, "resourceVersion", "resource_version"))
        return True
