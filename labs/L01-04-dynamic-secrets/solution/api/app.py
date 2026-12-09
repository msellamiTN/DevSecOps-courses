#!/usr/bin/env python3
"""L01-04 — minimal API reproducing the `vault read database/creds/app-readonly`
flow inside a container: fetch a dynamic lease from Vault, then use it to query
PostgreSQL — what a real service does per-request instead of holding static creds.
"""
import json
import os
import urllib.request

import psycopg2
from flask import Flask, jsonify

VAULT_ADDR = os.environ["VAULT_ADDR"]      # e.g. http://vault:8200 on the shared compose network
VAULT_TOKEN = os.environ["VAULT_TOKEN"]    # injected at runtime — never baked into the image
VAULT_ROLE = os.environ.get("VAULT_ROLE", "app-readonly")
DB_HOST = os.environ.get("DB_HOST", "lab-pg")
DB_NAME = os.environ.get("DB_NAME", "appdb")

app = Flask(__name__)


def dynamic_creds() -> dict:
    """HTTP twin of `vault read -format=json database/creds/<role>`."""
    req = urllib.request.Request(
        f"{VAULT_ADDR}/v1/database/creds/{VAULT_ROLE}",
        headers={"X-Vault-Token": VAULT_TOKEN},
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.load(resp)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/accounts")
def accounts():
    try:
        creds = dynamic_creds()
    except urllib.error.HTTPError as exc:
        return jsonify(
            error=f"Vault creds fetch failed: HTTP {exc.code} — is database/creds/{VAULT_ROLE} configured? (Tasks 2-3)"
        ), 502
    data = creds["data"]
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=data["username"],
            password=data["password"],
            connect_timeout=5,
        )
    except psycopg2.OperationalError as exc:
        return jsonify(
            error=f"Postgres connect failed: {exc} — is lab-pg running on this network? (Task 2)"
        ), 502
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT id, owner, balance::text FROM accounts ORDER BY id")
            rows = [{"id": i, "owner": o, "balance": b} for i, o, b in cur.fetchall()]
            cur.execute("SELECT current_user")
            db_user = cur.fetchone()[0]
    finally:
        conn.close()
    return jsonify(
        db_user=db_user,  # proves the dynamic role connected — not 'postgres'
        lease_id=creds["lease_id"],
        lease_duration_s=creds["lease_duration"],
        accounts=rows,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
