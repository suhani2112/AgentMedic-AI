"""Read-only tool agents. Fixed destinations, bounded response sizes and repairs."""
from collections import defaultdict, deque
from html import unescape
from threading import Lock
from typing import Literal, TypedDict
from urllib.parse import quote
import json
import re
import time

import httpx
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field, model_validator
from knowledge import store

TOOLS = {"research": ("Crossref", "OpenAlex"), "api": ("PyPI", "PyPI releases")}
OUTCOMES = defaultdict(lambda: deque(maxlen=40))
LOCK = Lock()
# Only transport failures count. Never route around access or quota responses.
BREAKERS = {}
TRANSIENT = {"server outage", "timeout", "network unavailable"}


def initial_provider(agent):
    primary, backup = TOOLS[agent]
    with LOCK:
        if agent == "research" and BREAKERS.get(primary, (0, 0))[1] > time.monotonic():
            return backup
    return primary


def observe(provider, fault):
    if provider != "Crossref":
        return
    with LOCK:
        count, until = BREAKERS.get(provider, (0, 0))
        if fault not in TRANSIENT:
            BREAKERS.pop(provider, None)
        elif until <= time.monotonic():
            BREAKERS[provider] = (0, time.monotonic()+30) if count >= 2 else (count+1, 0)



class Job(BaseModel):
    agent: Literal["research", "api"]
    query: str = Field(min_length=1, max_length=120)

    @model_validator(mode="after")
    def valid(self):
        self.query = self.query.strip()
        if not self.query or not any(c.isalnum() for c in self.query):
            raise ValueError("Enter a topic or package")
        if self.agent == "api" and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", self.query):
            raise ValueError("Invalid Python package name")
        return self


class State(TypedDict, total=False):
    agent: str
    query: str
    provider: str
    attempts: int
    fault: str
    cause: str
    status: str
    evidence: list
    trace: list
    guidance: str
    elapsed: int


class ReadError(Exception):
    pass


def fetch(client, provider, q):
    if provider == "OpenAlex":
        url = "https://api.openalex.org/works"
        params = {"search":q,"per_page":3,"select":"title,doi,abstract_inverted_index"}
    elif provider == "Crossref":
        url = "https://api.crossref.org/works"
        params = {"query.title":q,"filter":"has-abstract:true","rows":3,"select":"title,DOI,abstract"}
    else:
        name = re.sub(r"[-_.]+","-",q).lower()
        url = f"https://pypi.org/pypi/{name}/json" if provider=="PyPI" else f"https://pypi.org/simple/{name}/"
        params = {}
    accept = "application/vnd.pypi.simple.v1+json" if provider=="PyPI releases" else "application/json"
    with client.stream("GET", url, params=params, headers={"Accept":accept},timeout=8,follow_redirects=False) as response:
        code = response.status_code
        if code in (401,403):
            raise ReadError("permission denied")
        if code == 429:
            raise ReadError("rate limit")
        if code == 404:
            raise ReadError("not found")
        if code != 200:
            raise ReadError("server outage" if code>=500 else "unsupported response")
        body=bytearray()
        start=time.monotonic()
        for chunk in response.iter_bytes(16384):
            body.extend(chunk)
            if len(body)>2500000:
                raise ReadError("response too large")
            if time.monotonic()-start>12:
                raise ReadError("timeout")
        return json.loads(body)


def text(value):
    if not isinstance(value,str):
        return ""
    return " ".join(unescape(re.sub(r"<[^>]*>", " ",value)).split())


def papers(provider, payload):
    items = payload["results"] if provider=="OpenAlex" else payload["message"]["items"]
    result=[]
    for item in items[:3]:
        title=item.get("title")
        title=text(title[0] if isinstance(title,list) and title else title)
        doi=re.sub(r"^https?://doi.org/","",str(item.get("doi") or item.get("DOI") or ""),flags=re.I)
        if not title or not re.fullmatch(r"10\.\d{4,9}/[^\s?#]+",doi):
            continue
        abstract = text(item.get("abstract"))
        index=item.get("abstract_inverted_index")
        if isinstance(index,dict):
            words=sorted((i,w) for w,locations in index.items() for i in locations if isinstance(i,int) and 0<=i<110)
            abstract=text(" ".join(word for _,word in words))
        excerpt=re.split(r'(?<=[.!?])\s+',abstract,maxsplit=1)[0]
        if len(excerpt)>360:
            excerpt=excerpt[:356].rsplit(" ",1)[0]+"…"
        result.append(dict(title=title[:240],quote=excerpt or title[:240],
                           url="https://doi.org/"+quote(doi,safe="/:().-")))
    if not result:
        raise ReadError("no matching records")
    return result


def package(provider, payload, requested):
    info=payload["info"] if provider=="PyPI" else payload
    name=info["name"]
    if re.sub("[-_.]+","-",name.lower()) != re.sub("[-_.]+","-",requested.lower()):
        raise ReadError("identity mismatch")
    if provider=="PyPI":
        version=info["version"]
        if not isinstance(version,str) or not re.fullmatch(r"[0-9][A-Za-z0-9.+!_-]{0,79}",version):
            raise ReadError("invalid schema")
        title=f"{name} {version}"
        detail=text(info.get("summary"))[:280] or "Package identity verified."
    else:
        versions=info["versions"]
        if not isinstance(versions,list) or not versions:
            raise ReadError("invalid schema")
        title=f"{name} · {len(versions)} listed versions"
        detail="Release index only. Current version could not be verified."
    return [dict(title=title,quote=detail,url="https://pypi.org/project/"+quote(name,safe="")+"/")]


def build(client):
    def read(s):
        p=s["provider"]
        start=time.monotonic()
        records=[]
        try:
            doc=fetch(client,p,s["query"])
            records=papers(p,doc) if s["agent"]=="research" else package(p,doc,s["query"])
            fault=""
        except ReadError as exc:
            fault=str(exc)
        except httpx.TimeoutException:
            fault="timeout"
        except httpx.HTTPError:
            fault="network unavailable"
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
            fault="invalid schema"
        observe(p, fault)
        ms=round((time.monotonic()-start)*1000)
        trace=s["trace"]+[f"{p} · {fault or 'validated response'} · {ms} ms"]
        return dict(evidence=records, attempts=s["attempts"]+1, fault=fault,
                    cause=s.get("cause") or fault,trace=trace,elapsed=s["elapsed"]+ms)

    def repair(s):
        primary,alternate=TOOLS[s["agent"]]
        choices=[alternate,primary] if s["fault"] in ("server outage","timeout","network unavailable") else [alternate]
        with LOCK:
            def score(p):
                values=OUTCOMES[s["agent"],s["fault"],p]
                return (1+sum(values))/(2+len(values))
            chosen=max(choices,key=score)
        return dict(provider=chosen,trace=s["trace"]+[f"Repair · {'retry' if chosen==primary else 'switch to '+chosen}"])

    def finish(s):
        if s["attempts"]==2:
            with LOCK:
                OUTCOMES[s["agent"],s["cause"],s["provider"]].append(bool(s["evidence"]) and s["provider"]!="PyPI releases")
        status="Review" if s["fault"] or s["provider"]=="PyPI releases" else "Recovered" if s["cause"] else "Verified"
        reason=s["fault"] or s["cause"] or "healthy"
        guide=store.search(reason)[0]
        return dict(status=status,guidance=f"[{guide[1]}] {guide[2]}")

    def route(s):
        ok=s["fault"] in ("server outage","timeout","network unavailable","invalid schema","no matching records","identity mismatch")
        if s["trace"][0].startswith("Cooldown"):
            return "finish"
        return "repair" if ok and s["attempts"]==1 else "finish"

    graph=StateGraph(State)
    for node in (read, repair, finish):
        graph.add_node(node.__name__,node)
    graph.add_edge(START,"read")
    graph.add_conditional_edges("read",route)
    graph.add_edge("repair","read")
    graph.add_edge("finish",END)
    return graph.compile()


def execute(job, client):
    provider = initial_provider(job.agent)
    bypass = provider != TOOLS[job.agent][0]
    trace = ["Cooldown · Crossref unavailable, using OpenAlex"] if bypass else []
    state=build(client).invoke(dict(agent=job.agent,query=job.query,provider=provider,
                                    attempts=0,trace=trace,elapsed=0,
                                    cause="server outage" if bypass else ""))
    state.pop("query",None)
    return state
