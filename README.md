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

## Deploy the same source

Use a dedicated new Hugging Face Docker Space. In GitHub Actions settings add a repository secret named HF_TOKEN with permission to create and write the target Space and a variable named HF_SPACE set to your-username/AgentMedic-AI. Run Verify and publish on main. The publish step creates a public Space and uploads only the runtime files after tests and a container health check. Subsequent main pushes repeat this process. Never commit tokens. For manual publishing from the repo root, set the same environment variables, install huggingface_hub and run python publish.py.

Check /health and try both timeout scenarios after deployment. This is a shared demo with no authentication or rate limiting. Add tenant isolation, access controls, persistent storage and real trace evaluation before connecting production systems.
