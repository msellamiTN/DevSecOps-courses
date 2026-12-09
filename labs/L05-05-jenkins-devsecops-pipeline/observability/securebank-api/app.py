"""SecureBank demo API — stdlib-only service for the L05-05 observability flow.

Endpoints:
  GET /health    -> liveness for the HEALTHCHECK + ZAP baseline target
  GET /accounts  -> fake account list (IBANs are lab-only, masked)
  GET /balance   -> aggregate balance endpoint
Nothing here talks to a real datastore — it exists so the pipeline produces
a buildable, scannable, attestable artifact with a banking shape.
"""
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

_ACCOUNTS = [
    {"id": "acc-1001", "owner": "A. Martin", "iban": "FR76••••1234", "balance": 1042.50, "currency": "EUR"},
    {"id": "acc-1002", "owner": "S. Benali", "iban": "FR76••••5678", "balance": 287.10, "currency": "EUR"},
    {"id": "acc-1003", "owner": "Data2AI Treasury", "iban": "FR76••••9999", "balance": 15420.00, "currency": "EUR"},
]
_STARTED = time.time()


class Handler(BaseHTTPRequestHandler):
    def _json(self, code: int, body: dict) -> None:
        payload = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
        if self.path == "/health":
            self._json(200, {"status": "ok", "uptime_s": round(time.time() - _STARTED, 1)})
        elif self.path == "/accounts":
            self._json(200, {"accounts": _ACCOUNTS})
        elif self.path == "/balance":
            total = sum(a["balance"] for a in _ACCOUNTS)
            self._json(200, {"total": round(total, 2), "currency": "EUR"})
        else:
            self._json(404, {"error": "not_found", "path": self.path})

    def log_message(self, *_args) -> None:  # keep container logs clean
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
