"""A constrained recovery graph for a read-only inventory agent."""
import json
import os
from typing import TypedDict
import httpx
from langchain_core.prompts import PromptTemplate
from langgraph.graph import START, END, StateGraph
from sklearn.feature_extraction.text import TfidfVectorizer
from model import forecast
from knowledge import store

BOOK = {
    "retry": "Timeout upstream deadline exceeded. Retry the read once.",
    "unwrap": "JSON schema invalid wrapper. Extract the nested inventory record.",
    "normalize": "Lookup key missing. Strip whitespace and uppercase the SKU.",
    "stop": "Permission denied. Escalate to the service owner without retrying."
}
INDEX = TfidfVectorizer()
VECTORS = INDEX.fit_transform(BOOK.values())
CATALOG = {"AX7": 18, "KR2": 31}


class State(TypedDict, total=False):
    scenario: str
    sku: str
    window: list
    scores: dict
    action: str
    attempts: int
    error: str
    trace: list
    result: dict
    status: str
    reference: str


def observe(s):
    return dict(scores=forecast(s["window"]), attempts=0, trace=["Scored previous window"])


def read(s):
    case = s["scenario"]
    attempt = s["attempts"] + 1
    action = s.get("action", "")
    key = s["sku"]
    if case == "lookup":
        key = " " + key.lower()
    if action == "normalize":
        key = key.strip().upper()
    error, result = "", {}
    try:
        if case == "denied":
            raise PermissionError("permission denied")
        if case == "outage" or (case == "timeout" and attempt == 1):
            raise TimeoutError("upstream timeout")
        row = {"sku": key, "stock": CATALOG[key]}
        raw = json.dumps({"data": row} if case == "schema" else row)
        data = json.loads(raw)
        if action == "unwrap":
            data = data.get("data", {})
        if data != {"sku": s["sku"], "stock": CATALOG[s["sku"]]}:
            raise ValueError("invalid JSON schema")
        result = data
    except KeyError:
        error = "lookup key missing"
    except (ValueError, TimeoutError, PermissionError) as exc:
        error = str(exc)
    status = ("escalated" if error else "recovered" if attempt > 1 else "healthy")
    return dict(result=result, error=error, attempts=attempt, status=status,
                trace=s["trace"] + [f"Read {attempt} · " + (error or "verified SKU and stock")])


def retrieve(s):
    scores = (VECTORS @ INDEX.transform([s["error"]]).T).toarray().ravel()
    action = list(BOOK)[scores.argmax()] if scores.max() > .1 else "stop"
    if "permission" in s["error"]:
        action = "stop"
    matches = store.search(s["error"])
    context = " ".join(f"[{key}] {body}" for _, key, body in matches)
    return dict(action=action, reference=BOOK[action] + " " + context, trace=s["trace"] + ["Runbook · " + action])


graph = StateGraph(State)
graph.add_node("observe", observe)
graph.add_node("read", read)
graph.add_node("retrieve", retrieve)
graph.add_edge(START, "observe")
graph.add_edge("observe", "read")
graph.add_conditional_edges("read", lambda s: "retrieve" if s["error"] and s["attempts"] < 2 else END)
graph.add_conditional_edges("retrieve", lambda s: END if s["action"] == "stop" else "read")
agent = graph.compile()


def explain(s):
    reference = s.get("reference", "Inventory read verified.")
    if not os.getenv("OLLAMA_MODEL"):
        return reference, "Runbook"
    prompt = PromptTemplate.from_template(
        "Explain this inventory incident in two sentences using the retrieved guide. "
        "Respect the final outcome. Guide {guide}. Events {events}. Outcome {status}."
    ).format(guide=reference, events=s["trace"], status=s["status"])
    try:
        res = httpx.post("http://127.0.0.1:11434/api/generate", timeout=15,
                         json=dict(model=os.environ["OLLAMA_MODEL"], prompt=prompt, stream=False))
        res.raise_for_status()
        return res.json()["response"][:800], "Ollama"
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        return reference, "Runbook (model unavailable)"
