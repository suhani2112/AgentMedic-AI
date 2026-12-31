import json
import os
import sqlite3
from contextlib import closing
from typing import Literal
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from engine import agent, explain
from model import forecast

app = FastAPI(title="AgentMedic AI")
DB = os.getenv("DB_PATH", "runs.db")


class Window(BaseModel):
    latency_ms: float = Field(ge=0, le=60000)
    retries: int = Field(ge=0, le=20)
    error_rate: float = Field(ge=0, le=1)

    def features(self):
        return [self.latency_ms, self.retries, self.error_rate]


class Demo(Window):
    scenario: Literal["healthy", "timeout", "schema", "lookup", "denied", "outage"]
    sku: Literal["AX7", "KR2"] = "AX7"


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(data: Window):
    return forecast(data.features())


@app.post("/runs")
def run(data: Demo):
    s = agent.invoke(dict(scenario=data.scenario, sku=data.sku, window=data.features()))
    s["summary"], s["source"] = explain(s)
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, body TEXT)")
        db.execute("INSERT INTO runs(body) VALUES (?)", (json.dumps(s),))
        db.execute("DELETE FROM runs WHERE id <= (SELECT max(id)-500 FROM runs)")
    return s


@app.get("/runs")
def recent():
    with closing(sqlite3.connect(DB)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='runs'").fetchone():
            return []
        return [json.loads(row[0]) for row in db.execute("SELECT body FROM runs ORDER BY id DESC LIMIT 20")]
