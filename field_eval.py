"""Prospective public npm evaluation. Run without arguments to reproduce offline."""
import json
from pathlib import Path
import random
import sys
import tempfile
import time
from datetime import datetime, timezone
import numpy as np
import httpx
from sklearn.metrics import roc_auc_score
from collect_public import PACKAGES
from latency import evaluate, features
from monitor import Monitor
from package_agent import lookup

BASE = Path("public_reads.json")
FIELD = Path("field_reads.jsonl")


def prepare(rows):
    fit = evaluate(rows)
    train = [r["latency_ms"] for r in rows[5:5+fit["fit"]]]
    return fit, float(np.median(train))


def estimate(fit, history):
    x = (np.array(features(history))-fit["center"])/fit["scale"]
    return round(max(0.,float(np.expm1(x @ fit["coefficients"] + fit["intercept"]))),2)


def collect():
    fit, _ = prepare(json.loads(BASE.read_text()))
    names = PACKAGES.copy()
    random.Random(2027).shuffle(names)
    history = []
    with FIELD.open("x") as out, tempfile.TemporaryDirectory() as tmp, httpx.Client() as client:
        monitor = Monitor(str(Path(tmp)/"run.db"))
        for name in names:
            prediction = estimate(fit,history) if len(history)>=5 else None
            risk, events = [], []
            start = time.monotonic()
            stop = False
            try:
                lookup(name,monitor,client,risk.append,events.append)
            except (httpx.HTTPError,ConnectionError,TimeoutError,ValueError) as exc:
                stop = isinstance(exc,httpx.HTTPStatusError) and exc.response.status_code in (401,403,429)
            history.append(round(1000*(time.monotonic()-start)))
            row = dict(package=name,recorded_at=datetime.now(timezone.utc).isoformat(),
                       latency_ms=history[-1],prediction_ms=prediction,risk=risk[0],**events[0])
            print(json.dumps(row),file=out,flush=True)
            if stop:
                break
            time.sleep(.6)


if __name__=="__main__" and sys.argv[1:]==["--collect"]:
    collect()


def report(previous, rows):
    if len(rows)<6 or any(a["recorded_at"]>=b["recorded_at"]
                          for a,b in zip([previous[-1]]+rows,rows)):
        raise ValueError("Expected a later chronological batch")
    fit, median = prepare(previous)
    history = []
    errors = {k:[] for k in ("ridge","training_median","rolling_median","last_read")}
    for row in rows:
        duration = row["latency_ms"]
        if type(duration) is not int or duration < 0 or row["outcome"] not in ("healthy","recovered","escalated"):
            raise ValueError("Invalid outcome or duration")
        if len(history)>=5:
            expected = estimate(fit,history)
            if row["prediction_ms"]!=expected:
                raise ValueError("Recorded forecast does not match preceding reads")
            forecasts = [expected,median,np.median(history[-5:]),history[-1]]
            for series,pred in zip(errors.values(),forecasts):
                series.append(abs(duration-pred))
        history.append(duration)
    y = np.array([int(r["outcome"]!="healthy") for r in rows[1:]])
    if rows[0]["risk"] is not None:
        raise ValueError("Expected a cold monitor")
    base = sum(r["outcome"]!="healthy" for r in previous)/len(previous)
    risk = {}
    for name in ("linear","neural","historical_rate"):
        p = np.array([base if name=="historical_rate" else r["risk"][name] for r in rows[1:]])
        if not np.all((0<=p)&(p<=1)):
            raise ValueError("Invalid probability")
        risk[name]=dict(brier=round(float(np.mean((p-y)**2)),6),
                        mean_probability=round(float(p.mean()),6),
                        auc=round(float(roc_auc_score(y,p)),4) if len(set(y))==2 else None)
    return dict(start=rows[0]["recorded_at"],end=rows[-1]["recorded_at"],
                reads=len(rows),incidents=sum(r["outcome"]!="healthy" for r in rows),
                latency_samples=len(rows)-5,risk_samples=len(y),risk_incidents=int(y.sum()),
                mae_ms={k:round(float(np.mean(v)),2) for k,v in errors.items()},risk=risk)


if __name__=="__main__" and sys.argv[1:]!=["--collect"]:
    result=report(json.loads(BASE.read_text()),[json.loads(line) for line in FIELD.read_text().splitlines()])
    output=json.dumps(result,indent=2)+"\n"
    if sys.argv[1:]==["--check"]:
        if json.loads(Path("field_report.json").read_text())!=result:
            raise SystemExit("Field report differs from observations")
    else:
        Path("field_report.json").write_text(output)
    print(output)
