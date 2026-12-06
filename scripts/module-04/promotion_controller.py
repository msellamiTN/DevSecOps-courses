#!/usr/bin/env python3
"""Kubernetes PromotionRequest reconciliation core (adapter-neutral).

This module deliberately contains no Kubernetes SDK dependency. A production
adapter implements the client contract below using Kubernetes API calls and a
durable fencing store. Reconciliation is at-least-once, never exactly-once.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any, Callable, Protocol

_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_ENVIRONMENTS = {"development", "staging", "production"}


class ResourceVersionConflict(RuntimeError):
    """Raised by an adapter when Kubernetes rejects a stale resourceVersion."""


class PromotionClient(Protocol):
    def get_request(self, namespace: str, name: str) -> dict[str, Any]: ...
    def get_deployment(self, namespace: str, name: str) -> dict[str, Any] | None: ...
    def apply_deployment(self, namespace: str, manifest: dict[str, Any],
                         resource_version: str | None) -> dict[str, Any]: ...
    def update_status(self, namespace: str, name: str, resource_version: str,
                      status: dict[str, Any]) -> dict[str, Any]: ...
    def highest_fencing_token(self, resource: str) -> int: ...
    def accept_fencing_token(self, resource: str, token: int,
                             request_uid: str) -> bool: ...
    def publish_event_once(self, event_key: str, event: dict[str, Any]) -> None: ...


def canonical_request(spec: dict[str, Any]) -> dict[str, Any]:
    """Fields cryptographically bound by requestSha256; exclude that hash."""
    return {key: spec[key] for key in (
        "resource", "idempotencyKey", "fencingToken", "artifactDigest",
        "image", "environment", "replicas"
    ) if key in spec}


def request_sha256(spec: dict[str, Any]) -> str:
    payload = json.dumps(canonical_request(spec), sort_keys=True,
                         separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def validate_request(request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    metadata = request.get("metadata") or {}
    spec = request.get("spec") or {}
    required = ("resource", "idempotencyKey", "requestSha256",
                "fencingToken", "artifactDigest", "image", "environment")
    missing = [field for field in required if field not in spec]
    if missing:
        raise ValueError("PROMOTION_SPEC_MISSING:" + ",".join(missing))
    if not isinstance(spec["fencingToken"], int) or isinstance(spec["fencingToken"], bool) or spec["fencingToken"] <= 0:
        raise ValueError("PROMOTION_FENCING_TOKEN_INVALID")
    if spec["environment"] not in _ENVIRONMENTS:
        raise ValueError("PROMOTION_ENVIRONMENT_INVALID")
    if not _DIGEST.fullmatch(str(spec["artifactDigest"])):
        raise ValueError("PROMOTION_ARTIFACT_DIGEST_INVALID")
    if not _DIGEST.fullmatch(str(spec["requestSha256"])):
        raise ValueError("PROMOTION_REQUEST_DIGEST_INVALID")
    if (not isinstance(spec["image"], str)
            or not re.search(r"@sha256:[0-9a-f]{64}$", spec["image"])
            or spec["image"].rsplit("@", 1)[-1] != spec["artifactDigest"]):
        raise ValueError("PROMOTION_IMAGE_NOT_PINNED_TO_ARTIFACT")
    if not isinstance(spec["idempotencyKey"], str) or not spec["idempotencyKey"].strip():
        raise ValueError("PROMOTION_IDEMPOTENCY_KEY_INVALID")
    replicas = spec.get("replicas", 1)
    if not isinstance(replicas, int) or isinstance(replicas, bool) or not 1 <= replicas <= 50:
        raise ValueError("PROMOTION_REPLICAS_INVALID")
    if request_sha256(spec) != spec["requestSha256"]:
        raise ValueError("PROMOTION_REQUEST_DIGEST_MISMATCH")
    if not metadata.get("uid") or not metadata.get("resourceVersion"):
        raise ValueError("PROMOTION_METADATA_INCOMPLETE")
    return metadata, spec


class PromotionReconciler:
    """Idempotently converge a Deployment from a verified PromotionRequest.

    verify_request must authenticate authorization and artifact provenance; it
    must not merely trust fields stored in the CR. The fencing-store methods
    must be durable and atomic across controller replicas.
    """
    def __init__(self, client: PromotionClient,
                 verify_request: Callable[[dict[str, Any]], None]):
        self.client = client
        self.verify_request = verify_request

    def reconcile(self, namespace: str, name: str) -> dict[str, Any]:
        request = self.client.get_request(namespace, name)
        metadata = request.get("metadata") or {}
        try:
            metadata, spec = validate_request(request)
            uid = metadata["uid"]
            generation = metadata.get("generation", 1)
            resource = spec["resource"]
            token = spec["fencingToken"]
            self.verify_request(request)
            highest = self.client.highest_fencing_token(resource)
            if token < highest:
                raise ValueError("PROMOTION_STALE_FENCING_TOKEN")
            if token == highest:
                # A token may only be replayed by this exact CR UID.
                if not self.client.accept_fencing_token(resource, token, uid):
                    raise ValueError("PROMOTION_FENCING_TOKEN_REPLAY")
            elif not self.client.accept_fencing_token(resource, token, uid):
                raise ValueError("PROMOTION_FENCING_TOKEN_RACE")
            deployment_name = spec.get("deploymentName") or resource.split("/")[-1]
            current = self.client.get_deployment(namespace, deployment_name)
            desired = self._deployment(namespace, deployment_name, spec, uid)
            if self._matches(current, desired):
                observed = current
            else:
                rv = (current.get("metadata") or {}).get("resourceVersion") if current else None
                observed = self.client.apply_deployment(namespace, desired, rv)
            self.client.publish_event_once(
                f"{uid}:{generation}:promotion.accepted",
                {"type": "Normal", "reason": "PromotionAccepted",
                 "requestUID": uid, "requestName": name, "namespace": namespace, "generation": generation, "resource": resource})
            if self._rollout_ready(observed, desired):
                status = self._status(request, "Applied", "RolloutReady",
                                      "Desired generation is observed and all replicas are ready.")
                self._write_status(namespace, name, metadata, status, request.get("status"))
                self.client.publish_event_once(
                    f"{uid}:{generation}:promotion.applied",
                    {"type": "Normal", "reason": "PromotionApplied",
                     "requestUID": uid, "requestName": name, "namespace": namespace, "generation": generation, "resource": resource})
                return status
            status = self._status(request, "Applying", "DeploymentConverged",
                                  "Desired Deployment state has been applied; rollout is pending.")
            self._write_status(namespace, name, metadata, status, request.get("status"))
            return status
        except ResourceVersionConflict:
            # The controller runtime must requeue and re-read both objects.
            raise
        except (ValueError, PermissionError) as exc:
            status = self._status(request, "Rejected", str(exc), str(exc))
            self._write_status(namespace, name, metadata, status, request.get("status"))
            return status

    @staticmethod
    def _deployment(namespace: str, name: str, spec: dict[str, Any],
                    uid: str) -> dict[str, Any]:
        annotations = {
            "supplychain.data2ai.io/promotion-request-uid": uid,
            "supplychain.data2ai.io/resource": spec["resource"],
            "supplychain.data2ai.io/idempotency-key": spec["idempotencyKey"],
            "supplychain.data2ai.io/request-sha256": spec["requestSha256"],
            "supplychain.data2ai.io/fencing-token": str(spec["fencingToken"]),
            "supplychain.data2ai.io/artifact-digest": spec["artifactDigest"],
        }
        return {
            "apiVersion": "apps/v1", "kind": "Deployment",
            "metadata": {"name": name, "namespace": namespace,
                         "labels": {"app.kubernetes.io/managed-by": "data2ai-promotion-controller"},
                         "annotations": annotations},
            "spec": {"replicas": spec.get("replicas", 1),
                     "selector": {"matchLabels": {"app.kubernetes.io/name": name}},
                     "template": {"metadata": {"labels": {"app.kubernetes.io/name": name}},
                                  "spec": {"containers": [{"name": name,
                                                           "image": spec["image"],
                                                           "securityContext": {"allowPrivilegeEscalation": False,
                                                                               "readOnlyRootFilesystem": True,
                                                                               "runAsNonRoot": True}}]}}}
        }

    @staticmethod
    def _matches(current: dict[str, Any] | None,
                 desired: dict[str, Any]) -> bool:
        if not current:
            return False
        cm = current.get("metadata") or {}
        dm = desired["metadata"]
        cs = current.get("spec") or {}
        ds = desired["spec"]
        ccontainers = (((cs.get("template") or {}).get("spec") or {}).get("containers") or [])
        dcontainers = ds["template"]["spec"]["containers"]
        return (
            cm.get("annotations", {}).get("supplychain.data2ai.io/promotion-request-uid") == dm["annotations"]["supplychain.data2ai.io/promotion-request-uid"]
            and cm.get("annotations", {}).get("supplychain.data2ai.io/fencing-token") == dm["annotations"]["supplychain.data2ai.io/fencing-token"]
            and cs.get("replicas", 1) == ds["replicas"]
            and len(ccontainers) == 1 and ccontainers[0].get("image") == dcontainers[0]["image"]
        )

    @staticmethod
    def _rollout_ready(deployment: dict[str, Any],
                       desired: dict[str, Any]) -> bool:
        spec = desired["spec"]
        status = deployment.get("status") or {}
        generation = (deployment.get("metadata") or {}).get("generation")
        observed = status.get("observedGeneration", 0)
        replicas = spec["replicas"]
        return (generation is not None and observed >= generation
                and status.get("updatedReplicas", 0) >= replicas
                and status.get("availableReplicas", 0) >= replicas
                and status.get("readyReplicas", 0) >= replicas)

    @staticmethod
    def _status(request: dict[str, Any], phase: str, reason: str,
                message: str) -> dict[str, Any]:
        spec = request.get("spec") or {}
        status = {"phase": phase}
        digest = spec.get("requestSha256")
        if isinstance(digest, str) and _DIGEST.fullmatch(digest):
            status["observedRequestSha256"] = digest
        token = spec.get("fencingToken")
        if phase != "Rejected" and isinstance(token, int) and not isinstance(token, bool) and token > 0:
            status["acceptedFencingToken"] = token
        observed_generation = (request.get("metadata") or {}).get("generation", 1)
        condition = {
            "type": "Ready",
            "status": "True" if phase == "Applied" else "False",
            "reason": reason,
            "message": message,
            "observedGeneration": observed_generation,
        }
        previous = next((item for item in (request.get("status") or {}).get("conditions", [])
                         if item.get("type") == "Ready"), None)
        if previous and all(previous.get(key) == value for key, value in condition.items()):
            condition["lastTransitionTime"] = previous.get("lastTransitionTime")
        if not condition.get("lastTransitionTime"):
            condition["lastTransitionTime"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        status["conditions"] = [condition]
        return status

    def _write_status(self, namespace: str, name: str,
                      metadata: dict[str, Any], status: dict[str, Any],
                      current_status: dict[str, Any] | None = None) -> None:
        current = current_status or {}
        patch = dict(status)
        # JSON merge-patch nulls remove stale optional status fields.
        for field in ("observedRequestSha256", "acceptedFencingToken"):
            if field not in patch and field in current:
                patch[field] = None
            elif patch.get(field) is None and field not in current:
                patch.pop(field, None)
        owned_fields = ("phase", "observedRequestSha256", "acceptedFencingToken", "conditions")
        equivalent = True
        for field in owned_fields:
            desired_value = patch.get(field)
            current_value = current.get(field)
            if desired_value is None and current_value is None:
                continue
            if desired_value != current_value:
                equivalent = False
                break
        if equivalent:
            return
        self.client.update_status(namespace, name, metadata["resourceVersion"], patch)
