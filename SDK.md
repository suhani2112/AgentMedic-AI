# Use AgentMedic with a Python agent

Requires Python 3.10+ and Git. Create a virtual environment before installing. From a cloned checkout you can use `python -m pip install .` instead.

```bash
python -m pip install git+https://github.com/suhani2112/AgentMedic-AI.git
```

## Try it without an API key

```python
from agentmedic import monitor, export_runs, history

@monitor
def echo(question):
    return question.upper()

@monitor(name="inventory", read_only=True,
         verify=lambda result: isinstance(result, int) and result >= 0,
         fallback=lambda sku: 18)
def inventory(sku):
    return -1  # deliberate test of a rejected response

print(echo("hello"))
print(inventory("AX7"))
print(history("inventory", limit=1))
export_runs("runs.json")
```

Open [Agent studio](https://agentmedic-ai.onrender.com/) and expand **Python SDK**. Choose runs.json to inspect local counts, recoveries and average latency. The dashboard does not upload the file. Use a non-sensitive name for each agent.

## Wrap a LangChain or LangGraph runnable

Supply your own initialized runnable. Match the state schema of your graph.

```python
from agentmedic import monitor

@monitor(name="search.pipeline")
async def ask(question):
    return await agent.ainvoke({"question": question})
```

The default is observation only. This includes functions that send messages or change data. For explicitly idempotent reads, `read_only=True` permits one extra attempt on built-in TimeoutError or ConnectionError. A synchronous validator returning false triggers a configured alternate reader or raises InvalidResult. Auth errors propagate. The fallback takes the original arguments and must match the primary's sync or async type. Stream generators must be consumed inside a wrapped function. Configure network timeouts inside each agent.

SQLite defaults to ~/.agentmedic/events.db. Set AGENTMEDIC_DB to change the location. Retention is 5,000 events. The prior incident rate is the empirical fraction of recovered or reviewed calls in the previous 20 observations for this label. It is not an ML forecast. The SDK ranks allowed recovery actions by smoothed success for the same fault. Data includes label, timestamp, elapsed time, attempts, outcome, repair and exception class. Inputs, outputs, credentials and exception messages are not logged automatically. Avoid personal data in labels.

## Optional OpenTelemetry tracing

Pass a configured OpenTelemetry tracer to the decorator to emit one span per completed call, including retries. Configure the provider and exporter in the host application.

```python
from opentelemetry import trace
from agentmedic import monitor

@monitor(tracer=trace.get_tracer("orders"), name="lookup")
def lookup(client, order_id):
    return client.read(order_id)
```

The span includes the agent label, latency, attempts, outcome and recovery metadata. Avoid sensitive labels. No exporter is created by the SDK. Tracer failures leave the application result unchanged.
