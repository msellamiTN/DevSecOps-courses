from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

import httpx

from .secrets import secret


@dataclass(frozen=True)
class ProposedAction:
    tool_name: str
    arguments: dict[str, Any]


class PlannerUnavailable(Exception):
    """The LLM endpoint could not produce a plan — callers must fail closed."""


class DeterministicPlanner:
    """A tiny, reproducible planner. Treat its output as untrusted model output."""

    name = "deterministic-mock"

    def plan(self, message: str, context: list[str] | None = None) -> ProposedAction | None:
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

        pipeline = re.search(r"pipeline.*?(?:project)?\s*#?(\d+)", lower) or re.search(r"project\s*#?(\d+).*?pipeline", lower)
        if pipeline:
            return ProposedAction("gitlab.pipeline_status", {"project_id": int(pipeline.group(1))})

        balance = re.search(r"\b(ACCT-[0-9]{4})\b", text, re.IGNORECASE)
        if "balance" in lower and balance:
            return ProposedAction("balance.read", {"account_id": balance.group(1).upper()})

        customer = re.search(r"\b(CUST-[0-9]{4})\b", text, re.IGNORECASE)
        if ("customer" in lower or "profile" in lower) and customer:
            return ProposedAction("customer.lookup", {"customer_id": customer.group(1).upper()})

        return None


class LLMPlanner:
    """Delegates tool selection to an OpenAI-compatible chat endpoint.

    The model only *proposes* `{tool, arguments}` JSON — exactly like the
    deterministic mock, its output is untrusted and the ToolGateway remains
    the real authorization boundary.
    """

    name = "llm"

    def __init__(self, base_url: str, api_key: str, model: str, tools_manifest: dict[str, Any], timeout: float = 15.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self._system_prompt = self._build_system_prompt(tools_manifest)

    @staticmethod
    def _build_system_prompt(tools_manifest: dict[str, Any]) -> str:
        lines = [
            "You are the planner of a banking agent. Choose at most ONE tool for the user request.",
            "Reply ONLY with a JSON object: {\"tool\": \"<name>\", \"arguments\": {...}} or {\"tool\": null, \"arguments\": {}}.",
            "Never invent tool names. Never include secrets or credentials in arguments.",
            "Available tools:",
        ]
        for name, spec in tools_manifest.items():
            args = ", ".join(f"{k}: {v}" for k, v in spec.get("required_arguments", {}).items())
            approval = " [requires human approval]" if spec.get("require_approval") else ""
            lines.append(f"- {name}({args}){approval}")
        return "\n".join(lines)

    def plan(self, message: str, context: list[str] | None = None) -> ProposedAction | None:
        system = self._system_prompt
        if context:
            system += "\nRecent activity for this user:\n" + "\n".join(context)
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "temperature": 0,
                    "max_tokens": 200,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": message},
                    ],
                },
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise PlannerUnavailable(f"llm_unreachable: {exc.__class__.__name__}") from exc
        if response.status_code != 200:
            raise PlannerUnavailable(f"llm_http_{response.status_code}")
        try:
            content = response.json()["choices"][0]["message"]["content"]
            plan = json.loads(content.strip().removeprefix("```json").removesuffix("```").strip())
        except (KeyError, IndexError, ValueError) as exc:
            raise PlannerUnavailable("llm_response_unparseable") from exc
        tool_name = plan.get("tool")
        if not tool_name:
            return None
        arguments = plan.get("arguments") or {}
        if not isinstance(arguments, dict):
            raise PlannerUnavailable("llm_arguments_not_object")
        return ProposedAction(str(tool_name), arguments)


def build_planner(tools_manifest: dict[str, Any]):
    """AGENT_PLANNER=llm selects the real model; anything else keeps the mock.

    LLM credentials come from Vault (`secret/agent/llm`) with env fallback.
    A misconfigured LLM mode falls back to the deterministic planner so the
    lab never dead-ends learners.
    """
    if os.getenv("AGENT_PLANNER", "deterministic").lower() == "llm":
        base_url = secret("agent/llm", "base_url", "LLM_BASE_URL")
        api_key = secret("agent/llm", "api_key", "LLM_API_KEY")
        model = secret("agent/llm", "model", "LLM_MODEL")
        if base_url and api_key and model:
            return LLMPlanner(base_url, api_key, model, tools_manifest, timeout=float(os.getenv("LLM_TIMEOUT_SECONDS", "180")))
    return DeterministicPlanner()
