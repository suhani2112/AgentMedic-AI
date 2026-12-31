from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
import app


class PublicMode(TestCase):
    def test_no_shared_runs(self):
        with patch.object(app, "PUBLIC", True), TestClient(app.app) as client:
            page = client.get("/").text
            self.assertIn("Run Python check", page)
            self.assertIn("localRuns.unshift", page)
            self.assertIn('data-history="tab"', page)
            data = dict(scenario="schema", latency_ms=12, retries=0, error_rate=0)
            self.assertEqual(client.post("/runs", json=data).json()["status"], "recovered")
            self.assertEqual(client.get("/runs").json(), [])

    def test_health_available_under_load(self):
        with patch.object(app, "PUBLIC", True), TestClient(app.app) as client:
            with patch.object(app, "requests_window", app.deque([app.time.monotonic()]*60)):
                self.assertEqual(client.get("/packages/express").status_code, 429)
                self.assertEqual(client.get("/health").status_code, 200)
