from __future__ import annotations

import hmac
from dataclasses import dataclass

from .secrets import secret


@dataclass(frozen=True)
class Principal:
    actor_id: str


class AuthenticationError(Exception):
    pass


def authenticate_bearer(token: str | None) -> Principal:
    if not token:
        raise AuthenticationError("missing_bearer_token")

    # Expected tokens live in Vault (secret/agent/api-tokens) when VAULT_ADDR is
    # configured; the env vars remain the fallback for local/test runs.
    candidates = (
        ("agent/api-tokens", "analyst", "AGENT_API_TOKEN_ANALYST", "learner-01"),
        ("agent/api-tokens", "supervisor", "AGENT_API_TOKEN_SUPERVISOR", "supervisor-01"),
    )
    for path, key, env_name, actor_id in candidates:
        expected = secret(path, key, env_name)
        if expected and hmac.compare_digest(token.encode("utf-8"), expected.encode("utf-8")):
            return Principal(actor_id=actor_id)
    raise AuthenticationError("invalid_bearer_token")
