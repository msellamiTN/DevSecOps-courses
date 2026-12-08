#!/usr/bin/env python3
"""L01-03: AppRole login + KV v2 read + token self-revocation (stdlib only)."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path


def vault_request(url: str, method: str = "GET", payload: dict | None = None, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Vault-Token"] = token
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body else {}


def main() -> int:
    vault_addr = os.environ["VAULT_ADDR"].rstrip("/")
    kv_path = os.environ["VAULT_KV_PATH"].lstrip("/")
    role_id = Path(os.environ["VAULT_ROLE_ID_FILE"]).read_text(encoding="utf-8").strip()
    secret_id = Path(os.environ["VAULT_SECRET_ID_FILE"]).read_text(encoding="utf-8").strip()

    login = vault_request(
        f"{vault_addr}/v1/auth/approle/login",
        method="POST",
        payload={"role_id": role_id, "secret_id": secret_id},
    )
    client_token = login.get("auth", {}).get("client_token")
    if not client_token:
        raise RuntimeError("AppRole login response contained no client token")
    print("APPROLE_LOGIN: PASS")

    secret = vault_request(f"{vault_addr}/v1/{kv_path}", token=client_token)
    fields = secret.get("data", {}).get("data", {})
    username = fields.get("username")
    password = fields.get("password")
    if not username or not password:
        raise RuntimeError("Expected database fields missing from KV v2 response")
    print("KV_V2_READ: PASS")
    print(f"Database username: {username}")
    print("Database password: [REDACTED]")

    vault_request(f"{vault_addr}/v1/auth/token/revoke-self", method="POST", payload={}, token=client_token)
    print("TOKEN_REVOKE: PASS")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except FileNotFoundError as exc:
        raise SystemExit(f"Missing credential file: {exc.filename} — run: bash labs/module-01-vault/scripts/run-app.sh")
    except urllib.error.HTTPError as exc:
        if exc.code == 400:
            hint = "SecretID consumed or expired — run: bash labs/module-01-vault/scripts/run-app.sh"
        else:
            hint = "policy denied — check the app-read policy path from L01-02 (secret/data/securebank/db)"
        raise SystemExit(f"Vault HTTP {exc.code} — {hint}")
    except urllib.error.URLError as exc:
        raise SystemExit(f"Vault unreachable ({exc.reason}) — start it: cd labs/module-01-vault && docker compose up -d")
