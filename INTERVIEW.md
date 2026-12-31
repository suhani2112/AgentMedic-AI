# AgentMedic AI — interview guide

## Resume

**AgentMedic AI | Python, FastAPI, LangGraph, scikit-learn, Docker, GitHub Actions**

- Built a dashboard for read-only package monitoring and inventory fault simulation, with response validation, bounded retries and escalation.
- Compared logistic regression and a two-hidden-layer neural network on 1,000 synthetic holdout windows. Achieved AUROC of 0.824 and 0.826 respectively.
- Tested 28 controlled HTTP scenarios and integrated browser checks, a Docker health check and automated publishing to Hugging Face Spaces.

## Walkthrough

Start with a verified read. Inject the wrong package, then show the independent metadata lookup. Switch to permission denied to demonstrate a hard stop. Open Analytics to compare outcomes. Explain that injected failures demonstrate the policy under controlled conditions.

## Interview questions

**Why restrict retries?** Repeated attempts can increase load or cause duplicate effects. Only read-only operations are supported. Permission denial and rate limits stop the workflow.

**How does learning work?** The Python monitor ranks allowed repairs using recent verified outcomes with Laplace smoothing. The risk estimators are trained separately on synthetic data and do not update from each call.

**Why two models?** Logistic regression provides a baseline. The neural network can fit interactions. The small AUROC difference and slightly worse neural Brier score do not establish an advantage in production.

**What does the LLM control?** The optional browser model selects a sentence from retrieved guidance. The app verifies it against the retrieved text. Policy code decides whether to retry.

**What would you change for production?** Add authenticated tenants, durable trace storage, evaluation on labeled operational data, observability for provider drift and limits per user.

## Agent Studio questions

**How does retrieval work?** The document tool splits local text into numbered passages, scores query overlap with inverse document frequency weighting and returns up to three matches. The optional local generator receives those snippets. A source check discards unsupported generated text. Semantic mode uses normalized MiniLM embeddings with an optional local IndexedDB index.

**Why use a graph?** A read node validates external results. A conditional edge routes transient failures to a bounded repair node. A final node records the outcome, including partial information that requires human review.

**Do the four agents collaborate?** They share monitoring, and research, CSV or API results can feed a document follow-up with an exact quote check. Research and API checks use a server graph. CSV and document tools run locally. This design avoids sending user files to public providers.

**What is the health score?** Verified and recovered runs divided by total observed runs in a rolling window of 20 per card. A high score can include frequent retries, so I inspect the individual outcomes too.

**How do you test a model with no failure examples?** I do not report real-world classifier accuracy from a single-class batch. The real timing benchmark uses a time-ordered split. I test incident handling separately with controlled failures.

**What privacy boundaries apply?** Public research terms and Python package names leave the browser. Files stay local. The session log contains status and timing. Downloaded reports include evidence, so they should be checked before sharing.

## Mock interview in Hinglish

**Interviewer:** Is project ka sabse important design decision kya tha?

**Answer:** Maine monitoring aur automatic action ko separate rakha. SDK default mein ek hi call karta hai. Retry tabhi hota hai jab developer function ko read-only mark karta hai. Isse duplicate side effects ka risk kam hota hai.

**Interviewer:** Agar user “send my purchase back” likhe aur document mein “return products” ho toh?

**Answer:** Keyword search miss kar sakta hai. Semantic mode mein MiniLM question aur passages ke normalized vectors banata hai. Main cosine similarity se relevant passages rank karti hoon aur original passage show karti hoon. Low score par system review maangta hai.

**Interviewer:** Do agents milkar kaise kaam karte hain?

**Answer:** CSV agent numeric summaries nikalta hai. Handoff enable karne par Document Q&A un summaries se follow-up question ka evidence retrieve karta hai. Verification step check karta hai ki selected quote original output mein hai. Ye bounded workflow hai. Agents ko arbitrary actions execute karne ki permission nahi hai.

**Interviewer:** Kya aap hallucinations eliminate kar sakti hain?

**Answer:** Nahi. Main unsupported generated wording reject karti hoon. Exact quote bhi context ke bina misleading ho sakta hai, isliye evidence aur source dikhati hoon.
