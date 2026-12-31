import json
import os
import sqlite3
from contextlib import closing
from typing import Literal
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from dashboard import dashboard
from functools import lru_cache
from collections import deque
import time
from pydantic import BaseModel, Field
from engine import agent, explain
from model import forecast

app = FastAPI(title="AgentMedic AI")
DB = os.getenv("DB_PATH", "runs.db")


PUBLIC = os.getenv("PUBLIC_DEMO") == "1"
requests_window = deque()


@app.middleware("http")
async def capacity(request, call_next):
    if request.method == "POST" and request.url.path.rstrip("/") in ("/agents","/runs","/predict"):
        length = request.headers.get("content-length")
        if length is None or not length.isdecimal():
            return JSONResponse({"detail": "Content length required"}, status_code=411)
        if len(length)>5 or int(length)>8192:
            return JSONResponse({"detail": "Maximum body size is 8 KiB"}, status_code=413)
    if PUBLIC and request.url.path.startswith(("/packages/", "/runs", "/predict", "/agents")):
        now = time.monotonic()
        while requests_window and now - requests_window[0] >= 60:
            requests_window.popleft()
        if len(requests_window) >= 60:
            return JSONResponse({"detail": "Demo busy. Retry in one minute."}, status_code=429, headers={"Retry-After": "60"})
        requests_window.append(now)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith(("/packages/", "/runs", "/predict", "/agents")):
        response.headers["Cache-Control"] = "no-store"
    return response


class Window(BaseModel):
    latency_ms: float = Field(ge=0, le=60000)
    retries: int = Field(ge=0, le=20)
    error_rate: float = Field(ge=0, le=1)

    def features(self):
        return [self.latency_ms, self.retries, self.error_rate]


class Demo(Window):
    scenario: Literal["healthy", "timeout", "schema", "lookup", "denied", "outage"]
    sku: Literal["AX7", "KR2"] = "AX7"


@lru_cache(maxsize=2)
def page_html(public):
    return dashboard(server=True, public=public)


@app.get("/")
def home():
    return HTMLResponse(page_html(PUBLIC))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(data: Window):
    return forecast(data.features())


@app.post("/runs")
def run(data: Demo):
    s = agent.invoke(dict(scenario=data.scenario, sku=data.sku, window=data.features()))
    s["summary"], s["source"] = (s.get("reference", "Inventory read verified."), "Runbook") if PUBLIC else explain(s)
    if PUBLIC:
        return s
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, body TEXT)")
        db.execute("INSERT INTO runs(body) VALUES (?)", (json.dumps(s),))
        db.execute("DELETE FROM runs WHERE id <= (SELECT max(id)-500 FROM runs)")
    return s


@app.get("/runs")
def recent():
    if PUBLIC:
        return []
    with closing(sqlite3.connect(DB)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='runs'").fetchone():
            return []
        return [json.loads(row[0]) for row in db.execute("SELECT body FROM runs ORDER BY id DESC LIMIT 20")]


@app.get("/packages/{name}")
def package(name: str):
    """Fetch metadata only. Never run provider code or accept a caller-supplied URL."""
    import httpx
    from fastapi import HTTPException
    from package_agent import lookup, NAME
    from monitor import Monitor
    if not NAME.fullmatch(name):
        raise HTTPException(422, "Expected an unscoped lowercase package name")
    monitor = Monitor(os.getenv("TELEMETRY_PATH", "telemetry.db"))
    scores, events = [], []
    try:
        with httpx.Client() as client:
            data = lookup(name, monitor, client, scores.append, events.append)
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        raise HTTPException(code if code in (404, 429) else 502,
                            "Registry declined the read. No metadata accepted.") from exc
    except (httpx.HTTPError, ValueError, ConnectionError, TimeoutError) as exc:
        raise HTTPException(502, "Unable to verify metadata. Review the source.") from exc
    return {"result": data, "execution": events[0], "prior_risk": scores[0], "training": "synthetic"}

from agents import Job, execute
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(CORSMiddleware, allow_origins=["https://suhani2112-agentmedic-ai.static.hf.space"],
                   allow_methods=["POST"], allow_headers=["Content-Type"])


@app.post("/agents")
def agents(job: Job):
    import httpx
    with httpx.Client(headers={"User-Agent":"AgentMedicAI/1.0 (https://github.com/suhani2112/AgentMedic-AI)"}) as client:
        return execute(job,client)
