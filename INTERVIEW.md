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
