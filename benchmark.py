"""Reproducible held-out incident phrases and a controlled HTTP fault matrix."""
from collections import Counter
from tempfile import TemporaryDirectory
import httpx
from knowledge import store
from package_agent import lookup
from monitor import Monitor

queries = {
 "NET":["connection interrupted","offline","request took too long"],
 "HTTP":["gateway outage","server unavailable","bad gateway"],
 "DATA":["payload malformed","wrong version","broken schema"],
 "ACCESS":["authentication denied","permission","forbidden operation"],
 "QUOTA":["too many requests","rate exceeded","quota exhausted"],
 "NAME":["package missing","not found","unknown key"],
 "OK":["verified read","healthy","successful"]
}
hits = [store.search(q)[0][1] == k for k, rows in queries.items() for q in rows]
print(f"Runbook top-1 on hand-authored probes: {sum(hits)}/{len(hits)}")
counts = Counter()
with TemporaryDirectory() as tmp:
    for first in ["ok","timeout","schema","denied","quota","missing","outage"]:
        for second in ["ok","schema","timeout","denied"]:
            calls = []
            def respond(request):
                fault = second if calls else first
                calls.append(fault)
                if fault == "timeout":
                    raise httpx.ReadTimeout("test")
                if fault == "schema":
                    return httpx.Response(200, json={"name":"other","version":"1.2.3"})
                return httpx.Response({"denied":403,"quota":429,"missing":404,"outage":503,
                                       "ok":200}[fault], json={"name":"express","version":"1.2.3"})
            monitor = Monitor(f"{tmp}/{first}-{second}.db")
            accepted = False
            with httpx.Client(transport=httpx.MockTransport(respond)) as client:
                try:
                    accepted = lookup("express", monitor, client)["name"] == "express"
                except (httpx.HTTPStatusError, TimeoutError, ConnectionError, ValueError):
                    pass
            repairable = first in ("schema","timeout","outage")
            assert len(calls) == 1 + int(repairable)
            assert accepted == (first == "ok" or (repairable and second == "ok"))
            counts[monitor.recent("npm.metadata")[0][-1]] += 1
print("Controlled cases (not production traffic):",dict(counts))
