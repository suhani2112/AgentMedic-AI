# AgentMedic AI · placement kit

[Live dashboard](https://agentmedic-ai.onrender.com/) · [Repository](https://github.com/suhani2112/AgentMedic-AI) · [API](https://agentmedic-ai.onrender.com/docs)

## Resume

**AgentMedic AI | Python, FastAPI, LangGraph, scikit-learn, JavaScript, Supabase, Docker**

- Developed a dashboard for scholarly search, package validation, CSV analysis and document retrieval, with per-agent health indicators and downloadable execution reports.
- Implemented bounded LangGraph retries, provider fallback and permission-aware escalation. Validated recovery behavior across 28 controlled HTTP cases.
- Built browser-local evidence retrieval and integrated an optional quantized language model with exact-text verification. Added user-scoped PostgreSQL history for opted-in checks.

## 90-second demo in Hinglish

**0–20 seconds.** “Agar agent ko tool se galat answer mile toh kya hoga? Main pehle Live agent mein wrong-package test select karti hoon. First error injected hai. Backup request real hai. Trace mein dekh sakte hain ki agent ne package identity check ki aur phir result accept kiya.”

**20–45 seconds.** “Ab Agent studio mein research query run karte hain. Jab tak results aate hain, API check mein requests package verify kar sakte hain. Dono cards ki independent state hai. Research card ke DOI links se source inspect kar sakte hain.”

**45–65 seconds.** “Document Q&A mein return window puchti hoon. Answer ke saath matching passage dikhta hai. Agar main unrelated question puchun toh system review ke liye rok sakta hai. AI-generated text ko original passage se match karna padta hai.”

**65–90 seconds.** “Analytics mein outcome aur latency compare kar sakte hain. Prediction ka limitation bhi important hai. Public benchmark ke 80 reads mein failures zero the. Isliye us dataset par maine latency evaluate ki. Failure classifier ka original evaluation synthetic data par hai.”

## LinkedIn draft

What should an AI agent do when a tool returns the wrong result?

I built AgentMedic AI to explore that question. The dashboard lets you trace a failed read, inspect the recovery decision and see why a permission error stops the workflow.

The project includes scholarly search with DOI links, Python package checks, browser-based CSV analysis and document Q&A. I used FastAPI and LangGraph for bounded recovery, and an optional local language model for evidence selection.

One lesson from testing was knowing when the data could not support a claim. All 80 public package reads in my benchmark succeeded. I used them to evaluate latency, while keeping synthetic failure estimates clearly labeled.

Try the wrong-package scenario and compare it with permission denied. I’d love feedback on which failure cases to test next.

Demo https://agentmedic-ai.onrender.com/
Code https://github.com/suhani2112/AgentMedic-AI

#AIEngineering #LangGraph #Python #MachineLearning

## Optional SDK-focused resume bullet

- Packaged a sync/async Python monitoring SDK with local SQLite telemetry, opt-in bounded retries and a dashboard importer. Added browser-side MiniLM retrieval and source validation for document and cross-agent workflows.
