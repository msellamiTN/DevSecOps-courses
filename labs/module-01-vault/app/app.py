"""Minimal SecureBank client: AppRole login and KV v2 read using stdlib only."""

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def read_text_file(variable: str) -> str:
    path = Path(os.environ[variable])
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        raise RuntimeError(f"Credential file is empty: {variable}")
    return value


def request_json(url: str, method: str = "GET", payload: dict | None = None,
                 token: str | None = None) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Vault-Token"] = token
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        # Do not print response bodies: they may contain sensitive server details.
        raise RuntimeError(f"Vault API request failed with HTTP {exc.code}") from None
    except urllib.error.URLError:
        raise RuntimeError("Vault API is unreachable from the application container") from None


def main() -> int:
    vault_addr = os.environ.get("VAULT_ADDR", "http://vault:8200").rstrip("/")
    role_id = read_text_file("VAULT_ROLE_ID_FILE")
    secret_id = read_text_file("VAULT_SECRET_ID_FILE")

    login = request_json(
        f"{vault_addr}/v1/auth/approle/login",
        method="POST",
        payload={"role_id": role_id, "secret_id": secret_id},
    )
    client_token = login.get("auth", {}).get("client_token")
    if not client_token:
        raise RuntimeError("Vault AppRole login response did not contain a client token")

    secret_path = os.environ.get("VAULT_KV_PATH", "secret/data/securebank/db")
    secret = request_json(f"{vault_addr}/v1/{secret_path}", token=client_token)
    fields = secret.get("data", {}).get("data", {})
    username = fields.get("username")
    password = fields.get("password")
    if not username or not password:
        raise RuntimeError("Expected database fields were not found in the KV v2 response")

    request_json(f"{vault_addr}/v1/auth/token/revoke-self", method="POST", payload={}, token=client_token)

    print("APPROLE_LOGIN: PASS")
    print("KV_V2_READ: PASS")
    print("TOKEN_REVOKE: PASS")
    print(f"Database username: {username}")
    print("Database password: [REDACTED]")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        print(f"APPLICATION_ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
