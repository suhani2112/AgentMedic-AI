import unittest
import tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient
import app


class Lab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(app, "DB", tmp.name+"/test.db"))
        self.enterContext(patch.dict("os.environ", OLLAMA_MODEL=""))
        self.client = TestClient(app.app)
        self.data = dict(latency_ms=900, retries=1, error_rate=.1)

    def test_graph(self):
        self.assertEqual(self.client.get("/runs").json(), [])
        for case in ["healthy", "timeout", "lookup", "schema", "outage", "denied"]:
            with self.subTest(case=case):
                r = self.client.post("/runs", json=dict(self.data, scenario=case, sku="KR2")).json()
                self.assertEqual(r["attempts"], 1 if case in ["healthy","denied"] else 2)
                if case in ["outage", "denied"]:
                    self.assertEqual(r["status"], "escalated")
                    self.assertFalse(r["result"])
                else:
                    self.assertEqual(r["status"], "healthy" if case=="healthy" else "recovered")
                    self.assertEqual(r["result"], dict(sku="KR2", stock=31))
        self.assertEqual(len(self.client.get("/runs").json()), 6)

    def test_inputs(self):
        self.assertEqual(self.client.post("/predict", json=dict(self.data,error_rate=2)).status_code,422)
        self.assertEqual(self.client.post("/runs",json=dict(self.data,scenario="unknown")).status_code,422)
        scores = self.client.post("/predict",json=self.data).json()
        self.assertTrue(all(0 <= scores[k] <= 1 for k in ["linear","neural"]))

    def test_web(self):
        self.assertIn("Recovery lab", self.client.get("/").text)
        self.assertEqual(self.client.get("/health").status_code, 200)
