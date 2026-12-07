#!/usr/bin/env python3
"""Kubernetes Python-client adapter for the Module 04 reconciler.

The kubernetes package is imported only by the optional from_kubeconfig factory;
unit tests can inject API doubles without installing a cluster SDK.
"""
from __future__ import annotations

import copy
import hashlib
from datetime import datetime, timezone
from typing import Any

from scripts.module_04_promotion_controller import ResourceVersionConflict


class KubernetesPromotionClient:
    GROUP = "supplychain.data2ai.io"
    VERSION = "v1alpha1"
    PLURAL = "promotionrequests"

    def __init__(self, custom_objects_api: Any, apps_api: Any, core_api: Any,
                 fencing_store: Any, namespace: str = "supply-chain-system",
                 api_client: Any | None = None):
        self.custom_objects_api = custom_objects_api
        self.apps_api = apps_api
        self.core_api = core_api
        self.fencing_store = fencing_store
        self.namespace = namespace
        self.api_client = api_client or getattr(apps_api, "api_client", None)

    @classmethod
    def from_kubeconfig(cls, fencing_store: Any,
                        namespace: str = "supply-chain-system",
                        in_cluster: bool = False) -> "KubernetesPromotionClient":
        try:
            from kubernetes import client, config
        except ImportError as exc:
            raise RuntimeError(
                "KUBERNETES_PYTHON_CLIENT_REQUIRED: install the kubernetes package"
            ) from exc
        if in_cluster:
            config.load_incluster_config()
        else:
            config.load_kube_config()
        api_client = client.ApiClient()
        return cls(client.CustomObjectsApi(api_client),
                   client.AppsV1Api(api_client), client.CoreV1Api(api_client),
                   fencing_store, namespace, api_client)

    @staticmethod
    def _status_code(error: Exception) -> int | None:
        return getattr(error, "status", None)

    @staticmethod
    def _serialize(value: Any, api_client: Any | None) -> dict[str, Any]:
        if isinstance(value, dict):
            return copy.deepcopy(value)
        if api_client is None:
            raise RuntimeError("KUBERNETES_API_CLIENT_SERIALIZER_REQUIRED")
        return api_client.sanitize_for_serialization(value)

    def get_request(self, namespace: str, name: str) -> dict[str, Any]:
        return self.custom_objects_api.get_namespaced_custom_object(
            self.GROUP, self.VERSION, namespace, self.PLURAL, name
        )

    def get_deployment(self, namespace: str, name: str) -> dict[str, Any] | None:
        try:
            value = self.apps_api.read_namespaced_deployment(name, namespace)
            return self._serialize(value, self.api_client)
        except Exception as exc:
            if self._status_code(exc) == 404:
                return None
            raise

    def apply_deployment(self, namespace: str, manifest: dict[str, Any],
                         resource_version: str | None) -> dict[str, Any]:
        body = copy.deepcopy(manifest)
        metadata = body.setdefault("metadata", {})
        if resource_version is None:
            metadata.pop("resourceVersion", None)
            operation = lambda: self.apps_api.create_namespaced_deployment(namespace, body)
        else:
            metadata["resourceVersion"] = resource_version
            operation = lambda: self.apps_api.patch_namespaced_deployment(
                metadata["name"], namespace, body
            )
        try:
            result = operation()
            return self._serialize(result, self.api_client)
        except Exception as exc:
            if self._status_code(exc) in (404, 409):
                raise ResourceVersionConflict(
                    f"KUBERNETES_DEPLOYMENT_CONFLICT:{self._status_code(exc)}"
                ) from exc
            raise

    def update_status(self, namespace: str, name: str,
                      resource_version: str,
                      status: dict[str, Any]) -> dict[str, Any]:
        body = {"metadata": {"resourceVersion": resource_version},
                "status": copy.deepcopy(status)}
        try:
            return self.custom_objects_api.patch_namespaced_custom_object_status(
                self.GROUP, self.VERSION, namespace, self.PLURAL, name, body
            )
        except Exception as exc:
            if self._status_code(exc) == 409:
                raise ResourceVersionConflict("KUBERNETES_PROMOTIONREQUEST_STATUS_CONFLICT") from exc
            raise

    def highest_fencing_token(self, resource: str) -> int:
        return self.fencing_store.highest_fencing_token(resource)

    def accept_fencing_token(self, resource: str, token: int,
                             request_uid: str) -> bool:
        return self.fencing_store.accept_fencing_token(resource, token, request_uid)

    def publish_event_once(self, event_key: str, event: dict[str, Any]) -> None:
        request_uid = event["requestUID"]
        request_name = event["requestName"]
        namespace = event.get("namespace", self.namespace)
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        event_name = "promotion-" + hashlib.sha256(event_key.encode("utf-8")).hexdigest()[:32]
        body = {
            "apiVersion": "v1",
            "kind": "Event",
            "metadata": {
                "name": event_name,
                "namespace": namespace,
                "annotations": {"supplychain.data2ai.io/dedupe-key": event_key},
            },
            "involvedObject": {
                "apiVersion": f"{self.GROUP}/{self.VERSION}",
                "kind": "PromotionRequest",
                "name": request_name,
                "namespace": namespace,
                "uid": request_uid,
            },
            "reason": event["reason"],
            "message": (f"Promotion {event['reason']} for {event['resource']} "
                        f"generation {event['generation']}"),
            "source": {"component": "data2ai-promotion-controller"},
            "firstTimestamp": now,
            "lastTimestamp": now,
            "count": 1,
            "type": event["type"],
        }
        try:
            self.core_api.create_namespaced_event(namespace, body)
        except Exception as exc:
            if self._status_code(exc) == 409:
                return
            raise
