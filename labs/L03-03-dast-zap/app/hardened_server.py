"""Hardened local-only reference implementation for the L03-03 DAST lab.

This is a training reference, not a production-ready application.
It demonstrates contextual HTML escaping and baseline HTTP response headers.
"""
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

HOST = "127.0.0.1"
PORT = 8088
MAX_NAME_LENGTH = 120


class Handler(BaseHTTPRequestHandler):
    server_version = "Data2AI-DAST"
    sys_version = ""

    def _send_security_headers(self) -> None:
        """Apply the lab baseline consistently to every response."""
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
        )

    def _send_body(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/health":
            self._send_body(200, "application/json; charset=utf-8", b'{"status":"ok"}')
            return

        if parsed.path == "/profile":
            raw_name = parse_qs(parsed.query).get("name", ["guest"])[0]
            # Bound reflected input to keep the demo response predictable.
            name = raw_name[:MAX_NAME_LENGTH]
            # Contextual output encoding: untrusted data is rendered as text.
            safe_name = html.escape(name, quote=True)
            body = (
                "<!doctype html><html lang=\"en\"><head>"
                "<meta charset=\"utf-8\"><title>Profile</title></head>"
                f"<body><h1>Welcome {safe_name}</h1></body></html>"
            ).encode("utf-8")
            self._send_body(200, "text/html; charset=utf-8", body)
            return

        self._send_body(404, "text/plain; charset=utf-8", b"Not Found\n")

    def log_message(self, fmt: str, *args: object) -> None:
        # Keep standard access logging for the local training fixture.
        super().log_message(fmt, *args)


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), Handler)
    print(f"Hardened training target listening at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping hardened training target.")
    finally:
        server.server_close()
