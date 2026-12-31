import tempfile
import unittest
import httpx
from fastapi.testclient import TestClient
from app import app
from knowledge import store
from monitor import Monitor
from package_agent import lookup


class PackageAgent(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.monitor = Monitor(tmp.name + "/test.db")
        self.calls = []

    def run_case(self, status, body):
        def handler(req):
            self.calls.append(req.url.host)
            if len(self.calls) == 1:
                return httpx.Response(status, json=body)
            return httpx.Response(200, json={"name": "express", "version": "1.0.1"})
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            return lookup("express", self.monitor, client)

    def test_alternate_verification(self):
        row = self.run_case(200, {"name": "other", "version": "1.0.0"})
        self.assertEqual(self.calls, ["registry.npmjs.org", "cdn.jsdelivr.net"])
        self.assertEqual(row["version"], "1.0.1")
        self.assertEqual(self.monitor.recent("npm.metadata")[0][-1], "recovered")

    def test_no_bypass(self):
        for code in [401,403,404,429]:
            self.calls.clear()
            with self.assertRaises(httpx.HTTPStatusError):
                self.run_case(code, {})
            self.assertEqual(len(self.calls), 1)

    def test_invalid_input(self):
        self.assertEqual(TestClient(app).get("/packages/BadName").status_code, 422)

    def test_vectors(self):
        for q,k in [("gateway outage","HTTP"),("wrong schema","DATA"),
                    ("permission denied","ACCESS"),("timeout","NET"),
                    ("limit quota","QUOTA"),("not found","NAME"),("zzz","SAFE")]:
            self.assertEqual(store.search(q)[0][1], k)
