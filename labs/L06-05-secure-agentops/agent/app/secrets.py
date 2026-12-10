from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

import httpx


class SecretProvider:
    """Lookup interface for runtime secrets. Implementations must never log values."""

    def get(self, path: str, key: str) -> str | None:
        raise NotImplementedError


class EnvSecretProvider(SecretProvider):
    """Fallback provider mapping `path/key` onto a flat env-var name.

    `agent/api-tokens` + `analyst` -> AGENT_API_TOKENS_ANALYST
    """

    def get(self, path: str, key: str) -> str | None:
        env_name = (path + "_" + key).replace("/", "_").replace("-", "_").upper()
        value = os.getenv(env_name, "")
        return value or None


class VaultSecretProvider(SecretProvider):
    """Reads HashiCorp Vault KV v2 secrets under `secret/data/<path>`.

    The token comes from VAULT_TOKEN or the file pointed to by
    VAULT_TOKEN_FILE (the shared scoped-token volume seeded by vault-init).
    Only a least-privilege token reaches this container; the dev root token
    is visible to vault-init only.
    """

    def __init__(self, addr: str, token: str | None = None, timeout: float = 5.0):
        self.addr = addr.rstrip("/")
        self._token = token
        self.timeout = timeout
        self._cache: dict[tuple[str, str], str | None] = {}
        self._lock = threading.Lock()

    def _token_value(self) -> str | None:
        if self._token:
            return self._token
        token_file = os.getenv("VAULT_TOKEN_FILE", "")
        if token_file and Path(token_file).is_file():
            return Path(token_file).read_text(encoding="utf-8").strip() or None
        return None

    def get(self, path: str, key: str) -> str | None:
        cache_key = (path, key)
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]
        token = self._token_value()
        value: str | None = None
        if token:
            try:
                response = httpx.get(
                    f"{self.addr}/v1/secret/data/{path}",
                    headers={"X-Vault-Token": token},
                    timeout=self.timeout,
                )
                if response.status_code == 200:
                    data: dict[str, Any] = response.json().get("data", {}).get("data", {})
                    raw = data.get(key)
                    value = str(raw) if raw is not None else None
            except httpx.HTTPError:
                value = None
        with self._lock:
            self._cache[cache_key] = value
        return value


class ChainSecretProvider(SecretProvider):
    """Try Vault first, then environment variables. Cache the Vault half only."""

    def __init__(self, primary: SecretProvider, fallback: SecretProvider):
        self.primary = primary
        self.fallback = fallback

    def get(self, path: str, key: str) -> str | None:
        return self.primary.get(path, key) or self.fallback.get(path, key)


_provider: SecretProvider | None = None
_provider_lock = threading.Lock()


def secrets_provider() -> SecretProvider:
    """Build the process-wide provider. Tests can reset via `_reset_provider()`."""
    global _provider
    with _provider_lock:
        if _provider is None:
            fallback = EnvSecretProvider()
            addr = os.getenv("VAULT_ADDR", "")
            if addr:
                _provider = ChainSecretProvider(VaultSecretProvider(addr, os.getenv("VAULT_TOKEN")), fallback)
            else:
                _provider = fallback
        return _provider


def _reset_provider() -> None:
    global _provider
    with _provider_lock:
        _provider = None


def secret(path: str, key: str, env_fallback: str | None = None) -> str | None:
    """Convenience lookup: Vault KV `path.key`, falling back to `env_fallback` env var."""
    value = secrets_provider().get(path, key)
    if value:
        return value
    if env_fallback:
        return os.getenv(env_fallback) or None
    return None
