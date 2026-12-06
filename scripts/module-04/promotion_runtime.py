#!/usr/bin/env python3
"""PromotionRequest watch runtime with optional Lease leadership gating.

Without a leadership_check, this runtime is single-active-instance only.
"""
from __future__ import annotations

import logging
import time
from threading import Event
from typing import Any, Callable

from scripts.module_04_promotion_controller import ResourceVersionConflict
from scripts.module_04_kubernetes_adapter import KubernetesPromotionClient

LOGGER = logging.getLogger("data2ai.promotion-controller")


class LeadershipLost(RuntimeError):
    """Raised when the controller cannot prove current Lease leadership."""


class PromotionControllerRuntime:
    def __init__(self, reconciler: Any, custom_objects_api: Any,
                 namespace: str = "supply-chain-system",
                 watch_factory: Callable[[], Any] | None = None,
                 sleep: Callable[[float], None] = time.sleep,
                 max_conflict_retries: int = 4,
                 base_backoff_seconds: float = 0.2,
                 watch_timeout_seconds: int = 30,
                 leadership_check: Callable[[], bool] | None = None):
        if max_conflict_retries < 1:
            raise ValueError("RUNTIME_RETRIES_MUST_BE_POSITIVE")
        if base_backoff_seconds < 0:
            raise ValueError("RUNTIME_BACKOFF_MUST_NOT_BE_NEGATIVE")
        if watch_timeout_seconds < 1:
            raise ValueError("RUNTIME_WATCH_TIMEOUT_MUST_BE_POSITIVE")
        self.reconciler = reconciler
        self.custom_objects_api = custom_objects_api
        self.namespace = namespace
        self.watch_factory = watch_factory
        self.sleep = sleep
        self.max_conflict_retries = max_conflict_retries
        self.base_backoff_seconds = base_backoff_seconds
        self.watch_timeout_seconds = watch_timeout_seconds
        self.leadership_check = leadership_check
        self.resource_version: str | None = None

    def _assert_leadership(self) -> None:
        if self.leadership_check is not None and not self.leadership_check():
            raise LeadershipLost("PROMOTION_CONTROLLER_LEASE_NOT_HELD")

    def process_event(self, event: dict[str, Any]) -> dict[str, Any] | None:
        event_type = event.get("type")
        request = event.get("object") or {}
        metadata = request.get("metadata") or {}
        if event_type == "DELETED":
            return None
        name = metadata.get("name")
        namespace = metadata.get("namespace", self.namespace)
        if not name:
            LOGGER.warning("Ignoring watch event without metadata.name")
            return None

        for attempt in range(self.max_conflict_retries):
            self._assert_leadership()
            try:
                return self.reconciler.reconcile(namespace, name)
            except ResourceVersionConflict:
                if attempt + 1 >= self.max_conflict_retries:
                    LOGGER.error("Conflict retry budget exhausted for %s/%s", namespace, name)
                    raise
                delay = self.base_backoff_seconds * (2 ** attempt)
                LOGGER.warning("resourceVersion conflict for %s/%s; retrying in %.3fs",
                               namespace, name, delay)
                self.sleep(delay)
        return None

    def run_once(self, stop_event: Event) -> int:
        self._assert_leadership()
        if self.watch_factory is None:
            try:
                from kubernetes import watch
            except ImportError as exc:
                raise RuntimeError(
                    "KUBERNETES_PYTHON_CLIENT_REQUIRED: install the kubernetes package"
                ) from exc
            watcher = watch.Watch()
        else:
            watcher = self.watch_factory()

        processed = 0
        try:
            stream = watcher.stream(
                self.custom_objects_api.list_namespaced_custom_object,
                KubernetesPromotionClient.GROUP,
                KubernetesPromotionClient.VERSION,
                self.namespace,
                KubernetesPromotionClient.PLURAL,
                resource_version=self.resource_version,
                timeout_seconds=self.watch_timeout_seconds,
            )
            for event in stream:
                if stop_event.is_set():
                    break
                self._assert_leadership()
                obj = event.get("object") or {}
                rv = (obj.get("metadata") or {}).get("resourceVersion")
                self.process_event(event)
                # Advance only after successful reconciliation under leadership.
                if rv:
                    self.resource_version = rv
                processed += 1
        finally:
            stop = getattr(watcher, "stop", None)
            if callable(stop):
                stop()
        return processed

    def run(self, stop_event: Event) -> None:
        backoff = self.base_backoff_seconds
        while not stop_event.is_set():
            try:
                processed = self.run_once(stop_event)
                if processed == 0 and not stop_event.is_set():
                    self.sleep(backoff)
                backoff = self.base_backoff_seconds
            except LeadershipLost:
                # Re-check the Lease after backoff; never process as a follower.
                self.sleep(backoff)
                backoff = min(max(backoff * 2, self.base_backoff_seconds), 10.0)
            except ResourceVersionConflict:
                self.sleep(backoff)
                backoff = min(max(backoff * 2, self.base_backoff_seconds), 10.0)
            except Exception as exc:
                status = getattr(exc, "status", None)
                if status in (401, 403):
                    raise RuntimeError("PROMOTION_CONTROLLER_WATCH_FORBIDDEN") from exc
                if status == 410:
                    self.resource_version = None
                    backoff = self.base_backoff_seconds
                    continue
                LOGGER.exception("PromotionRequest watch failed; retrying")
                self.sleep(backoff)
                backoff = min(max(backoff * 2, self.base_backoff_seconds), 10.0)
