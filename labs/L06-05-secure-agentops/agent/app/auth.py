from __future__ import annotations

import hmac
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    actor_id: str


class AuthenticationError(Exception):
    pass


def authenticate_bearer(token: str | None) -> Principal:
    if not token:
        raise AuthenticationError("missing_bearer_token")

    candidates = (
        ("AGENT_API_TOKEN_ANALYST", "learner-01"),
        ("AGENT_API_TOKEN_SUPERVISOR", "supervisor-01"),
    )
    for env_name, actor_id in candidates:
        expected = os.getenv(env_name, "")
        if expected and hmac.compare_digest(token.encode("utf-8"), expected.encode("utf-8")):
            return Principal(actor_id=actor_id)
    raise AuthenticationError("invalid_bearer_token")
