#!/usr/bin/env python3
"""Real PostgreSQL-to-Kubernetes promotion effect integration test.

Runs against a disposable PostgreSQL service and a real Kind Kubernetes API
server. The first create deliberately loses its HTTP response after the API
server commits; the applier must recover by reading the live Deployment.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any
import sys

# Executing this file directly places scripts/module-04 on sys.path; add the
# repository root so the shared scripts namespace resolves consistently.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import psycopg
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException

from scripts.module_04_kubernetes_deployment_applier import (
    KubernetesDeploymentEffectApplier,
)
from scripts.module_04_postgres_effect_receiver import (
    PostgresEffectReceiver,
    StalePromotionEffect,
)
from scripts.module_04_postgres_gateway import PostgresPromotionGateway


NAMESPACE = "supply-chain-system"
RESOURCE = "securebank/staging"
IMAGE_DIGEST = "sha256:" + "e" * 64
IMAGE = "registry.example.invalid/securebank-api@" + IMAGE_DIGEST
REQUEST_UID_1 = "11111111-1111-4111-8111-111111111111"
REQUEST_UID_2 = "22222222-2222-4222-8222-222222222222"
DEPLOYMENT_NAME = "securebank-postgres-effect-probe"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


class DictAppsApi:
    """Adapt Kubernetes Python models to the applier's JSON-shaped contract."""

    def __init__(self, api: client.AppsV1Api):
        self.api = api
        self.serializer = client.ApiClient()

    def _dict(self, value: Any) -> dict[str, Any]:
        return self.serializer.sanitize_for_serialization(value)

    def read_namespaced_deployment(self, name: str, namespace: str) -> dict[str, Any]:
        return self._dict(self.api.read_namespaced_deployment(name, namespace))

    def create_namespaced_deployment(self, namespace: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._dict(self.api.create_namespaced_deployment(namespace, body))

    def patch_namespaced_deployment(
        self, name: str, namespace: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        return self._dict(self.api.patch_namespaced_deployment(name, namespace, body))


class CommitThenTimeoutAppsApi:
    """Commit a real API create, then simulate a lost response exactly once."""

    def __init__(self, wrapped: DictAppsApi):
        self.wrapped = wrapped
        self.lost_response = False

    def read_namespaced_deployment(self, name: str, namespace: str) -> dict[str, Any]:
        return self.wrapped.read_namespaced_deployment(name, namespace)

    def create_namespaced_deployment(self, namespace: str, body: dict[str, Any]) -> dict[str, Any]:
        result = self.wrapped.create_namespaced_deployment(namespace, body)
        if not self.lost_response:
            self.lost_response = True
            raise ApiException(status=504, reason="simulated response loss after API commit")
        return result

    def patch_namespaced_deployment(
        self, name: str, namespace: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        return self.wrapped.patch_namespaced_deployment(name, namespace, body)


def deployment(uid: str) -> dict[str, Any]:
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            "name": DEPLOYMENT_NAME,
            "annotations": {
                "supplychain.data2ai.io/promotion-request-uid": uid,
            },
        },
        "spec": {
            "replicas": 0,
            "selector": {"matchLabels": {"app": DEPLOYMENT_NAME}},
            "template": {
                "metadata": {"labels": {"app": DEPLOYMENT_NAME}},
                "spec": {
                    "containers": [{
                        "name": "api",
                        "image": IMAGE,
                        "imagePullPolicy": "IfNotPresent",
                        "terminationMessagePath": "/dev/termination-log",
                        "terminationMessagePolicy": "File",
                        "resources": {},
                    }],
                },
            },
        },
    }


def main() -> None:
    dsn = os.environ["DATA2AI_POSTGRES_TEST_DSN"]
    kubeconfig = os.environ["KUBECONFIG"]
    config.load_kube_config(config_file=kubeconfig)
    apps_api = client.AppsV1Api()

    with psycopg.connect(dsn) as db:
        db.execute(Path("infra/postgres/module-04-promotion-gateway/001_schema.sql").read_text())
        db.execute(Path("infra/postgres/module-04-promotion-gateway/002_effect_receipts.sql").read_text())
        db.execute(
            "TRUNCATE promotion_effects, promotion_outbox, "
            "promotion_operations, promotion_fencing"
        )

    gateway = PostgresPromotionGateway(lambda: psycopg.connect(dsn))
    receiver = PostgresEffectReceiver(lambda: psycopg.connect(dsn))
    base_api = DictAppsApi(apps_api)
    timeout_api = CommitThenTimeoutAppsApi(base_api)
    applier_with_timeout = KubernetesDeploymentEffectApplier(timeout_api, namespace=NAMESPACE)
    applier = KubernetesDeploymentEffectApplier(base_api, namespace=NAMESPACE)

    request = {"artifact_digest": IMAGE_DIGEST, "environment": "staging"}
    accepted_1 = gateway.apply(
        resource=RESOURCE,
        idempotency_key="kind-effect-001",
        fencing_token=1,
        request=request,
    )
    hash_1 = accepted_1["deployment"]["request_sha256"]

    # The Kubernetes API commits the Deployment, but the simulated response is
    # lost. The applier must recover by reading exact live state before the
    # PostgreSQL transaction can record the effect receipt.
    first = receiver.apply(
        resource=RESOURCE,
        idempotency_key="kind-effect-001",
        fencing_token=1,
        request_sha256=hash_1,
        deployment=deployment(REQUEST_UID_1),
        apply_deployment=applier_with_timeout,
    )
    require(timeout_api.lost_response, "CREATE_RESPONSE_LOSS_NOT_EXERCISED")
    require(first.get("replayed") is False, "FIRST_EFFECT_MUST_NOT_BE_REPLAY")
    require(first.get("metadata", {}).get("name") == DEPLOYMENT_NAME, "CREATE_RECOVERY_NO_DEPLOYMENT")
    require(
        first["metadata"]["annotations"]["supplychain.data2ai.io/fencing-token"] == "1",
        "FIRST_FENCING_ANNOTATION_MISMATCH",
    )
    print("PASS: real Kubernetes CREATE committed; simulated 504 recovered by read-after-error")

    callback_calls = 0

    def must_not_run(_: dict[str, Any]) -> dict[str, Any]:
        nonlocal callback_calls
        callback_calls += 1
        raise AssertionError("IDEMPOTENT_REPLAY_MUST_NOT_CALL_KUBERNETES")

    replay = receiver.apply(
        resource=RESOURCE,
        idempotency_key="kind-effect-001",
        fencing_token=1,
        request_sha256=hash_1,
        deployment=deployment(REQUEST_UID_1),
        apply_deployment=must_not_run,
    )
    require(replay.get("replayed") is True, "EFFECT_RECEIPT_REPLAY_NOT_RECOGNIZED")
    require(callback_calls == 0, "REPLAY_REPEATED_EXTERNAL_EFFECT")
    print("PASS: PostgreSQL effect receipt replays without a second Kubernetes mutation")

    accepted_2 = gateway.apply(
        resource=RESOURCE,
        idempotency_key="kind-effect-002",
        fencing_token=2,
        request=request,
    )
    hash_2 = accepted_2["deployment"]["request_sha256"]

    stale_called = False

    def stale_callback(_: dict[str, Any]) -> dict[str, Any]:
        nonlocal stale_called
        stale_called = True
        return {}

    try:
        receiver.apply(
            resource=RESOURCE,
            idempotency_key="kind-effect-001",
            fencing_token=1,
            request_sha256=hash_1,
            deployment=deployment(REQUEST_UID_1),
            apply_deployment=stale_callback,
        )
    except StalePromotionEffect as exc:
        require("STALE_OR_UNKNOWN" in str(exc), "UNEXPECTED_STALE_EFFECT_REASON")
    else:
        raise AssertionError("STALE_EFFECT_WAS_ACCEPTED")
    require(not stale_called, "STALE_EFFECT_REACHED_KUBERNETES")
    print("PASS: stale fencing token rejected before Kubernetes callback")

    second = receiver.apply(
        resource=RESOURCE,
        idempotency_key="kind-effect-002",
        fencing_token=2,
        request_sha256=hash_2,
        deployment=deployment(REQUEST_UID_2),
        apply_deployment=applier,
    )
    require(second.get("replayed") is False, "SECOND_EFFECT_MUST_NOT_BE_REPLAY")
    live = base_api.read_namespaced_deployment(DEPLOYMENT_NAME, NAMESPACE)
    annotations = live["metadata"]["annotations"]
    require(annotations["supplychain.data2ai.io/fencing-token"] == "2", "LIVE_FENCE_NOT_ADVANCED")
    require(annotations["supplychain.data2ai.io/idempotency-key"] == "kind-effect-002", "LIVE_KEY_NOT_ADVANCED")
    require(live["metadata"].get("resourceVersion"), "RESOURCE_VERSION_MISSING")
    print("PASS: newer promotion patched real Deployment using resourceVersion")

    with psycopg.connect(dsn) as db:
        fence = db.execute(
            "SELECT highest_fencing_token FROM promotion_fencing WHERE resource=%s",
            (RESOURCE,),
        ).fetchone()
        effect_count = db.execute(
            "SELECT count(*) FROM promotion_effects WHERE resource=%s",
            (RESOURCE,),
        ).fetchone()[0]
        outbox_count = db.execute(
            "SELECT count(*) FROM promotion_outbox WHERE resource=%s",
            (RESOURCE,),
        ).fetchone()[0]
    require(int(fence[0]) == 2, "POSTGRES_FENCE_HIGH_WATER_MARK_MISMATCH")
    require(effect_count == 2, "POSTGRES_EFFECT_RECEIPT_COUNT_MISMATCH")
    require(outbox_count == 2, "POSTGRES_OUTBOX_COUNT_MISMATCH")

    report = {
        "result": "PASS",
        "platform": "GitHub-hosted ubuntu-24.04 VM",
        "kubernetes": "Kind Kubernetes 1.30 API server",
        "postgresql": "PostgreSQL 16 service container",
        "resource": RESOURCE,
        "deployment": DEPLOYMENT_NAME,
        "highest_fencing_token": int(fence[0]),
        "effect_receipts": effect_count,
        "outbox_events": outbox_count,
        "scenarios": [
            "real Deployment create with response-loss recovery",
            "exact effect receipt replay without duplicate mutation",
            "stale fencing token rejected before Kubernetes callback",
            "newer token patches Deployment with resourceVersion",
        ],
    }
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/postgres-kind-effect-report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
