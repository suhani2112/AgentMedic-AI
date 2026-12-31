"""Compose both deployments from one interface."""
import json
import os
from pathlib import Path
from engine import agent
from knowledge import store
from model import models


def dashboard(server=False, public=True):
    cases = {}
    for sku in ([] if server else ["AX7", "KR2"]):
        for scenario in ["healthy", "timeout", "schema", "lookup", "denied", "outage"]:
            state = agent.invoke(dict(sku=sku, scenario=scenario, window=[0, 0, 0]))
            state["summary"] = state.get("reference", "Inventory read verified.")
            state["source"] = "Recorded graph run · runbook"
            cases[sku + scenario] = state
    
    weights = {}
    for name, pipe in models.items():
        scale, model = pipe[0], pipe[1]
        matrices, biases = (([model.coef_.T], [model.intercept_]) if name == "linear"
                            else (model.coefs_, model.intercepts_))
        weights[name] = dict(mean=scale.mean_.tolist(), std=scale.scale_.tolist(),
                             layers=[(w.tolist(), b.tolist()) for w, b in zip(matrices, biases)])
    
    script = "const cases=" + json.dumps(cases) + ", weights=" + json.dumps(weights) + """
    const runs=[]
    function predict(x, model){
     let a=x.map((v,i)=>(v-model.mean[i])/model.std[i])
     model.layers.forEach(([w,b],k)=>{
      a=b.map((bias,j)=>{
       const z=a.reduce((sum,v,i)=>sum+v*w[i][j],bias)
       return k===model.layers.length-1 ? 1/(1+Math.exp(-z)) : Math.max(0,z)
      })
     })
     return a[0]
    }
    function replay(data){
     const window=[data.latency_ms,data.retries,data.error_rate]
     const scores=Object.fromEntries(Object.entries(weights).map(([key,m])=>[key,predict(window,m)]))
     const s={...cases[data.sku+data.scenario],window,scores}
     runs.unshift(s)
     runs.splice(20)
     show(s)
     recordEvent("Replay",s.sku+" / "+s.scenario,s.status,null)
    }
    """

    script = "const kb=" + json.dumps(store.export()) + ";" + script
    html = Path("index.html").read_text()
    live = Path("live.html").read_text()
    if server:
        live = live.replace('<option value="normal">', '<option value="python">Python · FastAPI</option><option value="normal">')
        if public:
            html = html.replace("Shared demo history", "This tab only").replace('data-history="shared"', 'data-history="tab"')
    else:
        html = html.replace('<a href="/docs">API docs', '<a href="https://agentmedic-ai.onrender.com">Python app')
        html = html.replace('Inject a fault into an inventory agent and inspect each recovery step. Synthetic telemetry only.',
                            'Recorded LangGraph traces with browser scoring on synthetic inputs.')
        html = html.replace('Shared demo history', 'Replay history').replace('Run simulation →', 'Score & replay →')
        html = html.replace(" const runs=tabOnly?localRuns:await (await fetch('/runs')).json()", "")
        html = html[:html.index(" const r=await fetch")] + " replay(data)\n" + html[html.index(" await refresh()"):]
    html = html.replace('<!--CLOUD-->', Path('cloud.html').read_text() if (not server or os.getenv("RENDER_EXTERNAL_HOSTNAME") == "agentmedic-ai.onrender.com") else '')
    return (html.replace('<!--BOOT-->', '<script>'+script+'</script>')
            .replace('<!--LIVE-->', live)
            .replace('<!--STUDIO-->', Path('studio.html').read_text())
            .replace('<!--WORKSPACE-->', Path('workspace.html').read_text())
            .replace('<!--TRAINING-->', Path('training.html').read_text())
            .replace('<!--CHECK-->', Path('inspect.html').read_text())
            .replace('<!--ANALYTICS-->', Path('analytics.html').read_text())
            .replace('<!--FIELD-->', Path('field_report.json').read_text())
            .replace('<!--LATENCY-->', Path('latency_report.json').read_text())
            .replace('<!--THEME-->', Path('theme.css').read_text())
            .replace('<!--ENGINE-->', 'FastAPI + LangGraph' if server else 'Browser edition'))
