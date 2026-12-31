"""Instrument caller-owned, synchronous read-only tools without logging payloads."""
from contextlib import closing
import sqlite3
import time
from statistics import mean
from model import forecast


class Monitor:
    def __init__(self, path="telemetry.db"):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS calls(
                id INTEGER PRIMARY KEY, tool TEXT, ms REAL, attempts INTEGER,
                fault TEXT, action TEXT, outcome TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
            db.execute("CREATE INDEX IF NOT EXISTS by_tool ON calls(tool,id)")

    def recent(self, tool):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("""SELECT ms,attempts,fault,action,outcome FROM calls
                WHERE tool=? ORDER BY id DESC LIMIT 20""", (tool,)).fetchall()

    def read(self, tool, call, verify, *, fallback=None, on_forecast=None, on_result=None):
        """Caller supplies timeouts and a validator. Only use for idempotent reads."""
        rows = self.recent(tool)
        risk = forecast([mean(r[0] for r in rows), rows[0][1]-1,
                         mean(bool(r[2]) for r in rows)]) if rows else None
        if on_forecast:
            on_forecast(risk)
        start = time.monotonic()
        attempts, fault, action, outcome = 0, "", "none", "escalated"
        reader = call
        try:
            for attempts in (1, 2):
                try:
                    value = reader()
                except (TimeoutError, ConnectionError) as exc:
                    if attempts == 2:
                        raise
                    fault = type(exc).__name__
                else:
                    if verify(value):
                        outcome = "healthy" if attempts == 1 else "recovered"
                        return value
                    if attempts == 2 or fallback is None:
                        raise ValueError("Read failed verification")
                    fault = "invalid"
                # Rank allowed repairs with Laplace smoothing on recent verified outcomes.
                def score(candidate):
                    history = [r for r in rows if r[2:4] == (fault, candidate)]
                    return (1 + sum(r[4] == "recovered" for r in history))/(2 + len(history))
                options = ["fallback"] if fault == "invalid" else ["retry"]
                if fallback is not None and "fallback" not in options:
                    options.append("fallback")
                action = max(options, key=score)
                reader = fallback if action == "fallback" else call
        except Exception as exc:
            fault = fault or type(exc).__name__
            raise
        finally:
            ms = (time.monotonic() - start)*1000
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("""INSERT INTO calls(tool,ms,attempts,fault,action,outcome)
                    VALUES(?,?,?,?,?,?)""", (tool, ms, attempts, fault, action, outcome))
                db.execute("DELETE FROM calls WHERE id <= (SELECT max(id)-5000 FROM calls)")
            if on_result:
                on_result(dict(attempts=attempts, outcome=outcome, fault=fault, action=action))
