#!/usr/bin/env python3
"""PostgreSQL-fenced Kubernetes effect receiver reference implementation.

The receiver holds the resource fencing row lock while it invokes the
idempotent Kubernetes effect callback. A newer promotion cannot advance the
same resource fence until this callback returns and the effect receipt commits.
This is a bounded critical section, not a distributed transaction.
"""
from __future__ import annotations

import copy
import json
import re
from typing import Any, Callable

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


class StalePromotionEffect(RuntimeError):
    """The effect is not the currently accepted promotion."""


class PostgresEffectReceiver:
    def __init__(self, connection_factory: Callable[[], Any]):
        if not callable(connection_factory):
            raise ValueError("POSTGRES_CONNECTION_FACTORY_REQUIRED")
        self.connection_factory = connection_factory

    def apply(self, *, resource: str, idempotency_key: str,
              fencing_token: int, request_sha256: str,
              deployment: dict[str, Any],
              apply_deployment: Callable[[dict[str, Any]], dict[str, Any]]) -> dict[str, Any]:
        if not isinstance(resource, str) or not resource.strip():
            raise ValueError("RESOURCE_REQUIRED")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("IDEMPOTENCY_KEY_REQUIRED")
        if type(fencing_token) is not int or fencing_token <= 0:
            raise ValueError("FENCING_TOKEN_MUST_BE_POSITIVE_INTEGER")
        if not isinstance(request_sha256, str) or not _SHA256.fullmatch(request_sha256):
            raise ValueError("REQUEST_SHA256_INVALID")
        if not isinstance(deployment, dict):
            raise ValueError("DEPLOYMENT_MUST_BE_OBJECT")
        if not callable(apply_deployment):
            raise ValueError("DEPLOYMENT_APPLIER_REQUIRED")

        db = self.connection_factory()
        try:
            with db.transaction():
                with db.cursor() as cur:
                    # This is the same per-resource lock used by the promotion
                    # gateway. Hold it across the external effect to serialize
                    # newer fence acceptance against this Deployment mutation.
                    cur.execute(
                        "SELECT highest_fencing_token FROM promotion_fencing "
                        "WHERE resource=%s FOR UPDATE",
                        (resource,)
                    )
                    fence = cur.fetchone()
                    if fence is None or int(fence[0]) != fencing_token:
                        raise StalePromotionEffect("STALE_OR_UNKNOWN_FENCING_TOKEN")

                    cur.execute(
                        "SELECT resource, request_sha256, fencing_token, response_json "
                        "FROM promotion_operations WHERE idempotency_key=%s",
                        (idempotency_key,)
                    )
                    operation = cur.fetchone()
                    if operation is None:
                        raise StalePromotionEffect("PROMOTION_OPERATION_NOT_FOUND")
                    if (operation[0] != resource or operation[1].strip() != request_sha256
                            or int(operation[2]) != fencing_token):
                        raise StalePromotionEffect("PROMOTION_OPERATION_BINDING_MISMATCH")

                    operation_response = (json.loads(operation[3])
                                          if isinstance(operation[3], str) else operation[3])
                    artifact_digest = operation_response["deployment"]["artifact_digest"]
                    effect_manifest = copy.deepcopy(deployment)
                    annotations = effect_manifest.setdefault("metadata", {}).setdefault("annotations", {})
                    annotations.update({
                        "supplychain.data2ai.io/resource": resource,
                        "supplychain.data2ai.io/idempotency-key": idempotency_key,
                        "supplychain.data2ai.io/request-sha256": "sha256:" + request_sha256,
                        "supplychain.data2ai.io/fencing-token": str(fencing_token),
                        "supplychain.data2ai.io/artifact-digest": artifact_digest,
                    })
                    if not annotations.get("supplychain.data2ai.io/promotion-request-uid"):
                        raise ValueError("PROMOTION_REQUEST_UID_ANNOTATION_REQUIRED")

                    cur.execute(
                        "SELECT effect_json FROM promotion_effects WHERE idempotency_key=%s",
                        (idempotency_key,)
                    )
                    prior = cur.fetchone()
                    if prior:
                        result = json.loads(prior[0]) if isinstance(prior[0], str) else prior[0]
                        return {**result, "replayed": True}

                    # The callback must perform an idempotent, resourceVersion-
                    # aware Kubernetes create/patch and read-after-timeout check.
                    # It runs under the DB row lock; configure strict timeouts.
                    result = apply_deployment(effect_manifest)
                    if not isinstance(result, dict):
                        raise ValueError("DEPLOYMENT_APPLIER_RESULT_MUST_BE_OBJECT")
                    encoded = _canonical(result)
                    cur.execute(
                        "INSERT INTO promotion_effects "
                        "(idempotency_key, resource, request_sha256, fencing_token, effect_json) "
                        "VALUES (%s, %s, %s, %s, %s::jsonb)",
                        (idempotency_key, resource, request_sha256, fencing_token, encoded)
                    )
                    return {**result, "replayed": False}
        finally:
            db.close()
