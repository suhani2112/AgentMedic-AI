"""Local-first SDK. Never persist arguments, outputs or exception messages."""
import asyncio
from contextlib import closing
from functools import wraps
import inspect
import json
import os
from pathlib import Path
import sqlite3
import time
import warnings

__all__ = ["monitor", "history", "export_runs", "InvalidResult"]


class InvalidResult(ValueError):
    """The caller's validation rule rejected a tool response."""


def _connect():
    path = Path(os.getenv("AGENTMEDIC_DB", "~/.agentmedic/events.db")).expanduser()
    path.parent.mkdir(exist_ok=True, parents=True, mode=0o700)
    db = sqlite3.connect(path, timeout=1)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY, at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
        agent TEXT, latency_ms REAL, attempts INTEGER, outcome TEXT, fault TEXT,
        action TEXT, prior_incident_rate REAL)""")
    db.execute("CREATE INDEX IF NOT EXISTS agent_time ON events(agent,id)")
    return db


def history(agent=None, limit=100):
    """Return newest observations first, up to the 5,000 event retention limit."""
    with closing(_connect()) as db:
        sql = "SELECT * FROM events"
        args = []
        if agent is not None:
            sql += " WHERE agent=?"
            args.append(agent)
        sql += " ORDER BY id DESC LIMIT ?"
        return [dict(row) for row in db.execute(sql, args+[max(0,min(5000,int(limit)))])]


def export_runs(path, *, agent=None):
    rows = history(agent, 5000)
    Path(path).write_text(json.dumps({"schema":"agentmedic.v1","runs":rows}, indent=2), encoding="utf-8")
    return len(rows)


def _save(event):
    with closing(_connect()) as db, db:
        db.execute("""INSERT INTO events(agent,latency_ms,attempts,outcome,fault,action,prior_incident_rate)
                      VALUES(:agent,:latency_ms,:attempts,:outcome,:fault,:action,:prior_incident_rate)""",event)
        db.execute("DELETE FROM events WHERE id <= (SELECT max(id)-5000 FROM events)")


def _safe(fn, *args):
    try:
        return fn(*args)
    except (OSError, sqlite3.Error):
        warnings.warn("AgentMedic telemetry unavailable", RuntimeWarning, stacklevel=2)


def monitor(fn=None, *, name=None, read_only=False, fallback=None, verify=None, tracer=None):
    """Decorate a normal or coroutine function. Only read_only=True permits a second call."""
    if fallback is not None and not read_only:
        raise ValueError("Fallback requires an explicitly read-only call")
    if verify is not None and inspect.iscoroutinefunction(verify):
        raise TypeError("Use a synchronous validator")

    def publish(event):
        if tracer is not None:
            try:
                end = time.time_ns()
                span = tracer.start_span("agentmedic.run",
                    start_time=end-int(event["latency_ms"]*1_000_000),
                    attributes={"agentmedic."+k:v for k,v in event.items() if v is not None})
                span.end(end_time=end)
            except Exception:
                # Instrumentation failures must not change application results.
                pass
        _safe(_save,event)

    def decorate(func):
        if inspect.isgeneratorfunction(func) or inspect.isasyncgenfunction(func):
            raise TypeError("Wrap a function that consumes the stream instead")
        asynchronous = inspect.iscoroutinefunction(func)
        if fallback is not None and inspect.iscoroutinefunction(fallback) != asynchronous:
            raise TypeError("Fallback and primary must both be sync or both async")
        label = name or func.__qualname__

        def begin():
            rows = _safe(history,label,20) or []
            rate = sum(r["outcome"]!="verified" for r in rows)/len(rows) if rows else None
            return rows,dict(agent=label,prior_incident_rate=rate,attempts=1,
                             outcome="review",fault="",action="none")

        def repair(error, rows, event):
            fault = type(error).__name__
            if event["attempts"] > 1:
                event["fault"] += " / "+fault
                return None
            event["fault"] = fault
            if not read_only or not isinstance(error,(TimeoutError,ConnectionError,InvalidResult)):
                return None
            options = [] if isinstance(error,InvalidResult) else ["retry"]
            if fallback is not None:
                options.append("fallback")
            if not options:
                return None

            def rank(action):
                previous = [row for row in rows if row["action"]==action and row["fault"].split(" / ")[0]==fault]
                return (1+sum(r["outcome"]=="recovered" for r in previous))/(2+len(previous))
            action=max(options,key=rank)
            event.update(action=action,attempts=2)
            return func if action=="retry" else fallback

        def accept(value, event):
            if verify is not None and not verify(value):
                raise InvalidResult("Tool response failed validation")
            event["outcome"]="verified" if event["attempts"]==1 else "recovered"
            return value

        @wraps(func)
        def sync(*args, **kwargs):
            rows,event=begin()
            start=time.perf_counter()
            call=func
            try:
                while True:
                    try:
                        return accept(call(*args,**kwargs),event)
                    except Exception as exc:
                        call=repair(exc,rows,event)
                        if call is None:
                            raise
            finally:
                event["latency_ms"]=round((time.perf_counter()-start)*1000,3)
                publish(event)

        @wraps(func)
        async def async_call(*args, **kwargs):
            rows,event=await asyncio.to_thread(begin)
            start=time.perf_counter()
            call=func
            try:
                while True:
                    try:
                        return accept(await call(*args,**kwargs),event)
                    except asyncio.CancelledError:
                        event["fault"]="CancelledError"
                        raise
                    except Exception as exc:
                        call=repair(exc,rows,event)
                        if call is None:
                            raise
            finally:
                event["latency_ms"]=round((time.perf_counter()-start)*1000,3)
                await asyncio.to_thread(publish,event)
        return async_call if asynchronous else sync

    return decorate(fn) if fn is not None else decorate
