#!/usr/bin/env python3
"""Idempotent Kubernetes Deployment applier for the PostgreSQL effect receiver.

This adapter is intended to be called only inside PostgresEffectReceiver.apply.
The receiver owns the authoritative PostgreSQL row lock and fence check;
this class handles Kubernetes optimistic concurrency and ambiguous outcomes.
"""
from __future__ import annotations

import copy
import re
from typing import Any

from scripts.module_04_promotion_controller import ResourceVersionConflict

_PREFIX = "supplychain.data2ai.io/"
_REQUIRED = (
    "promotion-request-uid", "resource", "idempotency-key", "request-sha256",
    "fencing-token", "artifact-digest",
)
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


class KubernetesDeploymentEffectApplier:
    def __init__(self, apps_api: Any, namespace: str = "supply-chain-system"):
        if apps_api is None:
            raise ValueError("KUBERNETES_APPS_API_REQUIRED")
        if not isinstance(namespace, str) or not namespace.strip():
            raise ValueError("KUBERNETES_NAMESPACE_REQUIRED")
        self.apps_api = apps_api
        self.namespace = namespace

    @staticmethod
    def _status(exc: Exception) -> int | None:
        return getattr(exc, "status", None)

    @staticmethod
    def _serialize(value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return copy.deepcopy(value)
        raise RuntimeError("KUBERNETES_DEPLOYMENT_SERIALIZER_REQUIRED")

    @staticmethod
    def _identity(manifest: dict[str, Any]) -> tuple[str, str, int, str]:
        metadata = manifest.get("metadata") or {}
        annotations = metadata.get("annotations") or {}
        missing = [key for key in _REQUIRED if not annotations.get(_PREFIX + key)]
        if missing:
            raise ValueError("DEPLOYMENT_FENCE_ANNOTATIONS_MISSING:" + ",".join(missing))
        token_text = annotations[_PREFIX + "fencing-token"]
        if not re.fullmatch(r"[1-9][0-9]*", str(token_text)):
            raise ValueError("DEPLOYMENT_FENCING_TOKEN_INVALID")
        token = int(token_text)
        request_hash = annotations[_PREFIX + "request-sha256"]
        artifact_digest = annotations[_PREFIX + "artifact-digest"]
        if not _DIGEST.fullmatch(request_hash) or not _DIGEST.fullmatch(artifact_digest):
            raise ValueError("DEPLOYMENT_DIGEST_ANNOTATION_INVALID")
        spec = manifest.get("spec") or {}
        pod_spec = ((spec.get("template") or {}).get("spec") or {})
        containers = list(pod_spec.get("containers") or [])
        containers.extend(pod_spec.get("initContainers") or [])
        if not containers or any(
            not isinstance(c.get("image"), str)
            or not re.search(r"@sha256:[0-9a-f]{64}$", c["image"])
            for c in containers
        ):
            raise ValueError("DEPLOYMENT_CONTAINERS_MUST_USE_DIGEST_IMAGES")
        if not any(c["image"].endswith("@" + artifact_digest) for c in containers):
            raise ValueError("DEPLOYMENT_ARTIFACT_DIGEST_NOT_BOUND_TO_IMAGE")
        if not metadata.get("name"):
            raise ValueError("DEPLOYMENT_NAME_REQUIRED")
        return (str(annotations[_PREFIX + "idempotency-key"]),
                request_hash, token, artifact_digest)

    @staticmethod
    def _matches(live: dict[str, Any], desired: dict[str, Any]) -> bool:
        lm = live.get("metadata") or {}
        dm = desired.get("metadata") or {}
        la = lm.get("annotations") or {}
        da = dm.get("annotations") or {}
        keys = [key for key in _REQUIRED]
        if any(la.get(_PREFIX + key) != da.get(_PREFIX + key) for key in keys):
            return False
        ls = live.get("spec") or {}
        ds = desired.get("spec") or {}
        lp = ((ls.get("template") or {}).get("spec") or {})
        dp = ((ds.get("template") or {}).get("spec") or {})
        return (
            ls.get("replicas", 1) == ds.get("replicas", 1)
            and lp.get("containers") == dp.get("containers")
            and lp.get("initContainers", []) == dp.get("initContainers", [])
        )

    def _read(self, name: str) -> dict[str, Any] | None:
        try:
            return self._serialize(
                self.apps_api.read_namespaced_deployment(name, self.namespace)
            )
        except Exception as exc:
            if self._status(exc) == 404:
                return None
            raise

    def __call__(self, manifest: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(manifest, dict):
            raise ValueError("DEPLOYMENT_MANIFEST_MUST_BE_OBJECT")
        desired = copy.deepcopy(manifest)
        metadata = desired.setdefault("metadata", {})
        metadata["namespace"] = self.namespace
        key, request_hash, token, _ = self._identity(desired)
        name = metadata["name"]
        live = self._read(name)

        if live is not None:
            annotations = (live.get("metadata") or {}).get("annotations") or {}
            live_token_text = annotations.get(_PREFIX + "fencing-token", "0")
            try:
                live_token = int(live_token_text)
            except (TypeError, ValueError):
                raise RuntimeError("LIVE_DEPLOYMENT_FENCING_ANNOTATION_INVALID")
            if live_token > token:
                raise RuntimeError("LIVE_DEPLOYMENT_HAS_NEWER_FENCING_TOKEN")
            if live_token == token:
                if self._matches(live, desired):
                    return live
                raise RuntimeError("LIVE_DEPLOYMENT_TOKEN_REUSED_WITH_DIFFERENT_EFFECT")

        body = copy.deepcopy(desired)
        try:
            if live is None:
                return self._serialize(
                    self.apps_api.create_namespaced_deployment(self.namespace, body)
                )
            body.setdefault("metadata", {})["resourceVersion"] = (
                live.get("metadata") or {}
            ).get("resourceVersion")
            return self._serialize(
                self.apps_api.patch_namespaced_deployment(name, self.namespace, body)
            )
        except Exception as exc:
            # A timeout/connection loss may occur after the API server commits.
            # Read-after-error resolves only an exact desired-state match.
            try:
                observed = self._read(name)
            except Exception:
                raise exc
            if observed is not None and self._matches(observed, desired):
                return observed
            if self._status(exc) in (404, 409):
                raise ResourceVersionConflict(
                    f"KUBERNETES_DEPLOYMENT_CONFLICT:{self._status(exc)}"
                ) from exc
            raise
