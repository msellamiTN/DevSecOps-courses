"""d2-app — the fil-rouge application for module 00.

A 30-line HTTP service so the learner has a real artifact to containerize
before meeting the hardened SecureBank image in module 02.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body, code = b'{"status":"ok"}', 200
        else:
            body, code = b'{"app":"d2-notes","version":"0.1"}', 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), App).serve_forever()
