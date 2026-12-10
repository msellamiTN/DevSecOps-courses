from __future__ import annotations

import secrets
import time
from dataclasses import dataclass
from typing import Any

from .policy import PolicyEngine


@dataclass
class Approval:
    request_id: str
    requester_id: str
    tool_name: str
    arguments: dict[str, Any]
    created_at: float
    expires_at: float
    status: str = "pending"
    approver_id: str | None = None
    used: bool = False


class ApprovalStore:
    """In-memory training store; state is intentionally non-durable."""

    def __init__(self, ttl_seconds: int = 600):
        self.ttl_seconds = ttl_seconds
        self._items: dict[str, Approval] = {}

    def create(self, requester_id: str, tool_name: str, arguments: dict[str, Any]) -> Approval:
        now = time.time()
        request_id = secrets.token_urlsafe(18)
        item = Approval(request_id, requester_id, tool_name, dict(arguments), now, now + self.ttl_seconds)
        self._items[request_id] = item
        return item

    def approve(self, request_id: str, approver_id: str, policy: PolicyEngine) -> tuple[bool, str]:
        item = self._items.get(request_id)
        if not item:
            return False, "approval_request_not_found"
        if time.time() > item.expires_at:
            item.status = "expired"
            return False, "approval_expired"
        if item.status != "pending":
            return False, "approval_not_pending"
        if not policy.can_approve(approver_id):
            return False, "approver_role_required"
        if approver_id == item.requester_id:
            return False, "separation_of_duties_violation"
        item.status = "approved"
        item.approver_id = approver_id
        return True, "approved"

    def consume(self, request_id: str, requester_id: str, tool_name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
        item = self._items.get(request_id)
        if not item:
            return False, "approval_not_found"
        if time.time() > item.expires_at:
            item.status = "expired"
            return False, "approval_expired"
        if item.status != "approved" or item.used:
            return False, "approval_not_usable"
        if item.requester_id != requester_id or item.tool_name != tool_name or item.arguments != arguments:
            return False, "approval_binding_mismatch"
        item.used = True
        item.status = "consumed"
        return True, "approval_consumed"


class ToolGateway:
    """Policy-enforcing gateway; never trust planner-selected tools or arguments."""

    def __init__(self, policy: PolicyEngine, approvals: ApprovalStore | None = None):
        self.policy = policy
        self.approvals = approvals or ApprovalStore()

    def request_approval(self, request_id: str, approver_id: str) -> tuple[bool, str]:
        return self.approvals.approve(request_id, approver_id, self.policy)

    def execute(
        self,
        actor_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        approval_id: str | None = None,
    ) -> dict[str, Any]:
        allowed, reason = self.policy.authorize(actor_id, tool_name, arguments)
        if not allowed:
            return {"status": "denied", "reason": reason}

        if self.policy.requires_approval(tool_name):
            if not approval_id:
                approval = self.approvals.create(actor_id, tool_name, arguments)
                return {"status": "approval_required", "request_id": approval.request_id, "expires_in_seconds": self.approvals.ttl_seconds}
            consumed, consume_reason = self.approvals.consume(approval_id, actor_id, tool_name, arguments)
            if not consumed:
                return {"status": "denied", "reason": consume_reason}

        # Fixture-only business tools. The transaction operation has no external side effect.
        if tool_name == "balance.read":
            return {"status": "allowed", "result": {"account_id": arguments["account_id"], "available_balance": 1250.00, "currency": "TND", "source": "mock_fixture"}}
        if tool_name == "customer.lookup":
            return {"status": "allowed", "result": {"customer_id": arguments["customer_id"], "display_name": "Demo Customer", "classification": "fixture_only"}}
        if tool_name == "transaction.execute":
            return {"status": "simulated", "result": {"execution": "SIMULATED_ONLY", "amount": arguments["amount"], "destination_account": arguments["destination_account"], "external_side_effect": False}}
        if tool_name == "gitlab.pipeline_status":
            # Real external call — the PAT is pulled from Vault inside the tool.
            from . import tools

            return {"status": "allowed", "result": tools.gitlab_pipeline_status(arguments)}
        return {"status": "denied", "reason": "no_implementation_for_tool"}
