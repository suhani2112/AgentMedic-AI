---
title: AgentMedic AI
emoji: 🩺
colorFrom: indigo
colorTo: green
sdk: docker
app_port: 7860
---
# AgentMedic-AI

A fault-injection lab for a read-only inventory agent. Run a transient timeout, then a persistent outage. Both use the same retry policy. Only a verified stock value counts as recovery.

## Run locally

Use Python 3.12 in a fresh virtual environment. From the repository root run

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn app:app --port 7860
```

Alternatively run `docker compose up --build`. Open [the dashboard](http://localhost:7860) or [interactive API](http://localhost:7860/docs).

## How recovery works

```mermaid
flowchart TD
 A[Score telemetry] --> B[Read and verify stock]
 B -->|Valid| C[Return stock]
 B -->|First failure| D[Retrieve runbook]
 D -->|Allowed repair| B
 D -->|Denied or unknown| E[Escalate]
 B -->|Second failure| E
```

LangGraph limits execution to two reads. TF-IDF ranks four runbooks against the error text. The agent can normalize a SKU, unwrap JSON or retry a read. Permission failures stop immediately. Human review is a status, with no external notifications.

Set OLLAMA_MODEL to an installed local model name in the Python server environment to enable retrieval-augmented explanations. LangChain formats the retrieved guide and trace for Ollama on localhost. Generated text has no execution privileges. Default runs display the guide directly. The container runs standalone without Ollama.

## Prediction experiment

POST /predict accepts latency_ms, retries and error_rate (fraction from 0 to 1). POST /runs also accepts scenario and sku. GET /runs returns the latest 20 shared demo records. SQLite retains 500 per instance and may reset on restart in hosted environments. Use synthetic values only.

Run `python model.py` to reproduce [evaluation](evaluation.txt). Logistic regression and a two-hidden-layer neural network fit 4,000 generated windows at startup. A separate seed produces 1,000 holdout windows. Higher AUROC means better ranking. Lower Brier score means smaller probability error. The neural model ranks slightly better but has slightly higher probability error. Neither has been validated on production traces. Injected faults are selected independently of the forecast. History is for inspection and does not retrain the models.

## Public replay demo

[Open AgentMedic AI](https://huggingface.co/spaces/suhani2112/AgentMedic-AI)

The hosted Static Space runs both fitted models in JavaScript and replays 12 recorded LangGraph executions (six scenarios × two SKUs). History lasts until refresh. Run locally for live graph execution, API routes, SQLite and optional Ollama explanations.

Run `python export_demo.py` to build site/index.html. On main, GitHub Actions runs tests, checks the Docker API, exports the site, then uses the HF_TOKEN repository secret to publish the two static files to suhani2112/AgentMedic-AI. Forks must configure their own destination and workflow guard. Never commit credentials.

## Live response checker

The hosted lab also validates pasted inventory JSON in the browser. Select AX7 and try the default nested record, then change stock to 19. The checker can unwrap, normalize and parse integer strings. Conflicting values require review. This deterministic checker is independent of the replay and never sends the input to a model.

## Instrument a Python agent

Wrap a synchronous, read-only tool in the agent process. Use a stable tool label without sensitive identifiers. Set a timeout inside each reader. The monitor does not cancel blocked functions.

```python
from monitor import Monitor

monitor = Monitor()
def checked_inventory(primary, replica):
    return monitor.read(
        "inventory.AX7", primary,
        lambda row: isinstance(row, dict) and row.get("sku") == "AX7"
        and type(row.get("stock")) is int and row["stock"] >= 0,
        fallback=replica, on_forecast=print)
```

Pass zero-argument callables for primary and replica. The first prediction is None. Later calls score recent latency, last retry count and fault frequency using synthetic models. This is advisory only. For built-in TimeoutError or ConnectionError, a single repair is chosen by smoothed success rate over the last 20 calls for the same tool and fault. Invalid values can only use the replica. Other exceptions propagate. The SQLite telemetry.db file retains timing, label, exception class, action and outcome locally. Rotate it as needed. Run python -m unittest -v to exercise the feedback loop. No hosted Python agent or live LLM is connected.
