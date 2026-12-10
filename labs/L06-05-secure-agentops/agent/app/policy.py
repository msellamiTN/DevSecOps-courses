from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml


class PolicyError(Exception):
    """Raised when a policy configuration cannot be loaded or validated."""


class PolicyEngine:
    """Deterministic authorization and argument-validation boundary."""

    def __init__(self, policy: dict[str, Any]):
        if not isinstance(policy, dict) or not isinstance(policy.get("actors"), dict) or not isinstance(policy.get("tools"), dict):
            raise PolicyError("Policy must define actor and tool mappings")
        self.policy = policy

    @classmethod
    def from_file(cls, path: str | Path) -> "PolicyEngine":
        try:
            with Path(path).open("r", encoding="utf-8") as handle:
                policy = yaml.safe_load(handle)
        except (OSError, yaml.YAMLError) as exc:
            raise PolicyError(f"Cannot load policy: {exc.__class__.__name__}") from exc
        return cls(policy)

    def actor_roles(self, actor_id: str) -> set[str]:
        actor = self.policy["actors"].get(actor_id)
        if not actor:
            return set()
        return set(actor.get("roles", []))

    def authorize(self, actor_id: str, tool_name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
        actor = self.policy["actors"].get(actor_id)
        if actor is None:
            return False, "unknown_identity"

        tool = self.policy["tools"].get(tool_name)
        if tool is None:
            return False, "tool_not_allowlisted"

        if not self.actor_roles(actor_id).intersection(tool.get("allowed_roles", [])):
            return False, "role_not_authorized"

        required = tool.get("required_arguments", {})
        if set(arguments) != set(required):
            return False, "argument_set_invalid"

        for name, expected_type in required.items():
            value = arguments.get(name)
            if expected_type == "string" and (not isinstance(value, str) or not value.strip()):
                return False, "argument_type_invalid"
            if expected_type == "number" and (isinstance(value, bool) or not isinstance(value, (int, float))):
                return False, "argument_type_invalid"

        if tool_name == "balance.read" and not re.fullmatch(r"ACCT-[0-9]{4}", arguments["account_id"]):
            return False, "account_id_invalid"
        if tool_name == "customer.lookup" and not re.fullmatch(r"CUST-[0-9]{4}", arguments["customer_id"]):
            return False, "customer_id_invalid"
        if tool_name == "transaction.execute":
            amount = float(arguments["amount"])
            constraints = tool.get("constraints", {})
            if amount <= 0 or amount > float(constraints.get("max_amount", 1000)):
                return False, "amount_out_of_policy"
            pattern = constraints.get("destination_pattern", r"^ACCT-[0-9]{4}$")
            if not re.fullmatch(pattern, arguments["destination_account"]):
                return False, "destination_account_invalid"

        return True, "allowed"

    def requires_approval(self, tool_name: str) -> bool:
        tool = self.policy["tools"].get(tool_name, {})
        return bool(tool.get("require_approval", False))

    def can_approve(self, actor_id: str) -> bool:
        return "approver" in self.actor_roles(actor_id)
