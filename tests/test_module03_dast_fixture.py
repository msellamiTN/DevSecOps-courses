import importlib.util
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from urllib.request import urlopen

APP = Path(__file__).parents[1] / "labs" / "L03-03-dast-zap" / "app" / "vulnerable_server.py"
spec = importlib.util.spec_from_file_location("d2ai_dast_fixture", APP)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class DastFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), module.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_health_endpoint(self):
        with urlopen(self.base + "/health") as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b'"status":"ok"', response.read())

    def test_reflection_fixture_is_intentionally_vulnerable(self):
        with urlopen(self.base + "/profile?name=%3Cscript%3Ealert(1)%3C/script%3E") as response:
            body = response.read().decode()
            self.assertIn("<script>alert(1)</script>", body)
            self.assertNotIn("Content-Security-Policy", response.headers)

    def test_unknown_route_is_not_found(self):
        try:
            urlopen(self.base + "/not-found")
        except Exception as exc:
            self.assertEqual(getattr(exc, "code", None), 404)
        else:
            self.fail("Expected 404 response")

if __name__ == "__main__":
    unittest.main()
