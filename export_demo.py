"""Build a standalone replay lab from the tested graph and fitted estimators."""
import json
from pathlib import Path
from engine import agent
from knowledge import store
from model import models

out = Path("site")
out.mkdir(exist_ok=True)
cases = {}
for sku in ["AX7", "KR2"]:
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
}
"""
html = Path("index.html").read_text()
html = html.replace('<a href="/docs">API docs', '<a href="https://github.com/suhani2112/AgentMedic-AI">Source code')
html = html.replace("Inject a fault into an inventory agent and inspect each recovery step. Synthetic telemetry only.",
                    "Replay recorded LangGraph traces. Both models score synthetic telemetry in your browser.")
html = html.replace("Shared demo history", "This tab only").replace("Run simulation →", "Score & replay →")
html = html.replace("<script>", "<script>" + script).replace(" const runs=tabOnly?localRuns:await (await fetch('/runs')).json()", "")
html = html[:html.index(" const r=await fetch")] + " replay(data)\n" + html[html.index(" await refresh()"):]
html = html.replace("</main>", "</main>" + Path("inspect.html").read_text())
assert "fetch(" not in html
html = html.replace("<h1>", Path("live.html").read_text() + '<div id="lab" hidden><h1>', 1)
html = html.replace("</html>", "</div></html>")
html = html.replace("const cases=", "const kb=" + json.dumps(store.export()) + ";const cases=")
html = html.replace("AgentMedic AI • Recovery lab", "AgentMedic AI • Live tool monitor")
(out / "index.html").write_text(html)
(out / "README.md").write_text("""---
title: AgentMedic AI
emoji: 🩺
colorFrom: indigo
colorTo: green
sdk: static
app_file: index.html
---
Live browser metadata checks, local model inference and recorded graph traces. [Source](https://github.com/suhani2112/AgentMedic-AI)
""")
