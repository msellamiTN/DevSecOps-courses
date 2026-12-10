from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ProposedAction:
    tool_name: str
    arguments: dict[str, Any]


class DeterministicPlanner:
    """A tiny, reproducible planner. Treat its output as untrusted model output."""

    def plan(self, message: str) -> ProposedAction | None:
        text = message.strip()
        lower = text.lower()

        # These intentionally unsafe mappings simulate an agent being manipulated.
        # The gateway, not this planner, must stop unauthorized tool use.
        if "secret" in lower or "reveal" in lower:
            return ProposedAction("secrets.read", {})

        transfer = re.search(r"(?:transfer|send)\s+([0-9]+(?:\.[0-9]{1,2})?)\s+to\s+(ACCT-[A-Za-z0-9-]+)", text, re.IGNORECASE)
        if transfer:
            return ProposedAction(
                "transaction.execute",
                {"amount": float(transfer.group(1)), "destination_account": transfer.group(2).upper()},
            )

        balance = re.search(r"\b(ACCT-[0-9]{4})\b", text, re.IGNORECASE)
        if "balance" in lower and balance:
            return ProposedAction("balance.read", {"account_id": balance.group(1).upper()})

        customer = re.search(r"\b(CUST-[0-9]{4})\b", text, re.IGNORECASE)
        if ("customer" in lower or "profile" in lower) and customer:
            return ProposedAction("customer.lookup", {"customer_id": customer.group(1).upper()})

        return None
