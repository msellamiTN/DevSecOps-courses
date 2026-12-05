"""Intentionally vulnerable local-only DAST fixture. Never deploy."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            body = b'{"status":"ok"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/profile":
            name = parse_qs(parsed.query).get("name", ["guest"])[0]
            # Deliberate reflected XSS: no contextual output encoding.
            body = f"<html><body><h1>Welcome {name}</h1></body></html>".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            # Deliberately missing baseline security headers.
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, fmt, *args):
        # Keep access logs minimal; never log request bodies or secrets.
        super().log_message(fmt, *args)

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8088), Handler)
    print("Training-only target listening at http://127.0.0.1:8088")
    server.serve_forever()
