"""Fit a next-read latency benchmark from sequential public observations only."""
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def features(ms):
    values = np.log1p(np.asarray(ms[-5:],dtype=float))
    return [values[-1], values.mean(), values.std(), values[-1]-values[0]]


def evaluate(rows):
    if len(rows)<60 or any(a["recorded_at"]>=b["recorded_at"] for a,b in zip(rows,rows[1:])):
        raise ValueError("Need at least 60 sequential timestamps")
    ms = [r["latency_ms"] for r in rows]
    if any(type(m) is not int or m<0 for m in ms):
        raise ValueError("Invalid duration")
    x=np.array([features(ms[:i]) for i in range(5,len(ms))])
    y=np.array(ms[5:])
    cut=int(len(y)*.75)
    model=make_pipeline(StandardScaler(),Ridge(alpha=10.0))
    model.fit(x[:cut],np.log1p(y[:cut]))
    estimates=np.maximum(0,np.expm1(model.predict(x[cut:])))
    target=y[cut:]
    baseline=float(np.median(y[:cut]))
    error=float(np.mean(abs(target-estimates)))
    reference=float(np.mean(abs(target-baseline)))
    return dict(reads=len(ms), incidents=sum(r['outcome']!='healthy' for r in rows),
                fit=cut, test=len(target), date=rows[-1]['recorded_at'][:10],
                mae=round(error,2), median_mae=round(reference,2),
                actual=target.tolist(), forecast=estimates.round(2).tolist(),
                coefficients=model[1].coef_.tolist(), intercept=float(model[1].intercept_),
                center=model[0].mean_.tolist(),scale=model[0].scale_.tolist())


if __name__=="__main__":
    result=evaluate(json.loads(Path("public_reads.json").read_text()))
    Path("latency_report.json").write_text(json.dumps(result,indent=2)+"\n")
    print({k:v for k,v in result.items() if not isinstance(v,list)})
