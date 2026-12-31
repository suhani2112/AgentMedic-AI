import unittest
import httpx
from agents import BREAKERS, Job, OUTCOMES, execute
from fastapi.testclient import TestClient
from app import app


class Studio(unittest.TestCase):
    def setUp(self):
        BREAKERS.clear()
        self.addCleanup(BREAKERS.clear)
        OUTCOMES.clear()
        self.calls=[]

    def run_tools(self,agent,answers):
        def respond(req):
            self.calls.append(req.url.host)
            status,data=answers.pop(0)
            return httpx.Response(status,json=data)
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            return execute(Job(agent=agent,query="requests"),client)

    def test_provider_repair(self):
        result=self.run_tools("research",[(503,{}),(200,{"results":[
            {"title":"Paper","doi":"10.1234/paper","abstract_inverted_index":{"Supported":[0],"sentence.":[1]}}]})])
        self.assertEqual(result["status"],"Recovered")
        self.assertEqual(result["evidence"][0]["quote"],"Supported sentence.")
        self.assertEqual(self.calls,["api.crossref.org","api.openalex.org"])

    def test_primary_and_quota(self):
        result=self.run_tools("research",[(200,{"message":{"items":[
            {"title":["Paper"],"DOI":"10.1234/paper","abstract":"<p>Supported sentence. More text.</p>"}]}})])
        self.assertEqual(result["evidence"][0]["quote"],"Supported sentence.")
        self.assertEqual(self.run_tools("research",[(429,{})])["attempts"],1)

    def test_denial(self):
        for code in [401,403,404,429]:
            res=self.run_tools("api",[(code,{})])
            self.assertEqual((res["attempts"],res["status"]),(1,"Review"))

    def test_partial(self):
        result=self.run_tools("api",[(200,{"info":{"name":"other","version":"1.0"}}),
                                     (200,{"name":"requests","versions":["1.0"]})])
        self.assertEqual(result["status"],"Review")
        self.assertIn("Release index only",result["evidence"][0]["quote"])

    def test_learning(self):
        self.run_tools("api",[(503,{}),(503,{})])
        result=self.run_tools("api",[(503,{}),(200,{"info":{"name":"requests","version":"1.0"}})])
        self.assertEqual(result["status"],"Recovered")
        self.assertIn("retry", result["trace"][1])
        self.assertEqual(result["attempts"],2)

    def test_schemas(self):
        with TestClient(app) as c:
            for query in ["https://example.org", "../", ""]:
                self.assertEqual(c.post("/agents",json=dict(agent="api",query=query)).status_code,422)

    def test_cooldown(self):
        for _ in range(3):
            self.run_tools("research",[(503,{}),(503,{})])
        result=self.run_tools("research",[(200,{"results":[
            {"title":"Paper","doi":"10.1234/paper","abstract_inverted_index":{"Verified":[0]}}]})])
        self.assertEqual(self.calls[-1],"api.openalex.org")
        self.assertEqual(result["status"],"Recovered")
        self.assertEqual(result["attempts"],1)
        BREAKERS["Crossref"]=(0,0)
        self.run_tools("research",[(403,{})])
        self.assertEqual(self.calls[-1],"api.crossref.org")

    def test_request_limits(self):
        with TestClient(app) as c:
            self.assertEqual(c.post("/agents",json={"query":"a"*9000}).status_code,413)
            self.assertEqual(c.get("/health").headers["x-content-type-options"],"nosniff")
