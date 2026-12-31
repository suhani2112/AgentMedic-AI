# AgentMedic-AI

[Open the browser dashboard](https://suhani2112-agentmedic-ai.static.hf.space/) · [Python dashboard](https://agentmedic-ai.onrender.com/) · [API reference](https://agentmedic-ai.onrender.com/docs) · [CI and deployment](https://github.com/suhani2112/AgentMedic-AI/actions)

AgentMedic monitors tool calls, validates results and records when a recovery succeeds or requires human review. The free dashboard supports a real Python API, local document processing and controlled failure demonstrations.

[Python SDK quickstart](SDK.md)

## Try a collaborative workflow

Open **Agent studio → Data analysis**. Enable **Send results to Document Q&A**, keep the example question and run. The CSV agent computes summaries. The document agent receives the evidence, searches for the requested measure and checks its quote. Inspect the trace or use **Print / Save as PDF**. The same handoff is available for research and package metadata. A handoff uses the previous agent’s result. It never sends a follow-up to an external provider.

For paraphrases, use **Document Q&A → Semantic**. The optional MiniLM download is about 45 MB with its runtime. Choose up to eight files (5 MB each, 20 MB total). The local index filters up to 120 passages by cosine similarity and ranks matches using 85% similarity and 15% query term coverage. Failed semantic searches can fall back to keyword matching over 6,000 passages. Editing the merged text removes file attribution. The storage checkbox saves the most recent text and vectors in this browser. **Delete saved document** removes that saved copy. Clear studio separately to remove open inputs. Devices shared with others should leave storage off.

## Agent studio

Open **Agent studio** and run any card. Start a second card while the first is waiting. Health shows verified and recovered runs divided by the last 20 runs for that card. This is a session metric, not service uptime.

| Agent | Input and execution | Verification and limits |
|---|---|---|
| Research | Public topic → LangGraph → OpenAlex or Crossref | DOI format and title checks, up to three sources and extractive summaries. No full-paper fact checking. |
| Data analysis | Local UTF-8 CSV, up to 5 MB, 100 columns, 10,000 rows | Handles quoted delimiters, tabs and semicolons. Reports blanks, duplicates, numeric ranges and totals. Rejects inconsistent row widths. |
| Document Q&A | Local TXT, Markdown, CSV, PDF (including scans) or DOCX up to 5 MB | Retrieves keyword or MiniLM matches and quotes passages. Low overlap triggers review. Matching text can still be irrelevant. |
| API check | Public Python package name → PyPI | Validates name and version. A release index without a verified current version remains in review. |

Research and API checks use direct Crossref or PyPI reads in the browser edition by default. The optional Python route sends public inputs to Render and its providers. Direct reads stop on error. Studio files are processed locally. Optional browser storage keeps the latest collection, including file names and vectors, across sessions in IndexedDB. Files are limited to one million extracted characters and PDFs to 80 pages. Pages without text use Tesseract.js OCR locally. For mixed pages or broken text layers, choose **Read every PDF page as an image** before uploading. English is the default, with Hindi + English available. The engine and language data require network access on first use. Check extracted text, especially numbers, before relying on it. OCR takes up to 90 seconds per page before the app reports a timeout. Downloaded reports can contain excerpts. Review before sharing. Source summary runs without model downloads. The optional local SmolLM2 or larger Qwen2.5 model (roughly 800 MB) selects an evidence quote. If the generated text is unsupported, a deterministic source excerpt replaces it. This guards against unsupported output, not every kind of hallucination. SmolLM2 downloads about 205 MB on first use.

The server permits at most two reads. The second action is ranked by recent outcomes per task, fault and provider in process memory. Results reset when the service restarts. Permission and quota errors stop immediately. Studio analytics excludes file names, contents and queries. Cloud history and personal training exclude studio events.

## Operations

- **Auto-plan** selects a numeric column, research abstract or package record for one local evidence check. It skips unsuitable evidence. Choose **Qwen** under Auto-plan to set a goal. The local model chooses a record among the first eight or stops. The app validates the index and limits the handoff to that record. Invalid outputs fall back to rules. Neither planner can request new network destinations. Text matching cannot guarantee that the chosen evidence answers the goal. The report records signals and actions. These signals do not prove the underlying cause.
- Three transient Crossref failures open a 30-second circuit breaker per process. Research requests during cooldown use only OpenAlex. Permission and quota responses stop the current run. Live registry guidance is available in English and Hindi.
- **Analytics** reports median and P95 for the latest 20 timed events in the selected view. Three consecutive reviews on a live source trigger an in-tab alert. A verified or recovered result on that source clears it. Alerts do not run in the background.
- **Training** compares an event-rate baseline, logistic regression and a four-unit neural network by holdout Brier score. Only logistic regression is eligible for live estimates. Precision, recall and F1 use a 0.50 threshold. ROC AUC gives tied pairs half credit. Evaluation uses the newest quarter of examples. Repeated evaluation and small samples limit interpretation.
- Run `python load_check.py` in a fresh process to exercise 200 local ASGI dashboard reads with eight concurrent workers and verify the public 60-request limit. This excludes network latency and remote hosting. JSON POST routes require a declared length up to 8192 bytes.

## Two-minute demo

1. In **Live agent**, run the Python check on express. The API reads public metadata and validates the response.
2. Choose **Test · wrong package returned**. A deliberately invalid response triggers a browser read from the backup. Look for Recovered.
3. Open **Recovery lab** and simulate a transient timeout. On Render, LangGraph executes the recovery. The static edition replays a recorded trace.
4. Use **Analytics** to separate sources, compare response times and export results. Saving on this device is optional. It keeps the latest 200 events in local browser storage for this site. Clear history removes analytics, not the separate in-memory traces. Refresh to reset those traces.

The free Render server may need time to wake up. [Browser edition](https://suhani2112-agentmedic-ai.static.hf.space/) remains available separately.

## Architecture

```mermaid
flowchart TD
    UI[Unified dashboard] --> API[FastAPI]
    API --> G2[LangGraph research and API checks]
    G2 --> T[Read and validate]
    T -->|Recoverable first failure| B2[Rank allowed repairs]
    B2 --> T
    T -->|Resolved or stop| H[Evidence and status]
    UI --> Local[Local CSV and document tools]
    Local --> E[Source excerpts]
    E --> QA[Manual or rule-based document follow-up]
    QA --> VQ[Check quote against upstream evidence]
    H --> E
    E --> AI[Optional on-device AI]
    API --> M[Python monitor]
    M --> N[npm or jsDelivr]
    API --> G[LangGraph recovery lab]
    G --> V[Verified inventory response or review]
    UI --> B[Browser checks and fault injection]
    B --> N
    UI --> R[Runbook retrieval and optional local AI]
    UI --> A[Analytics and JSON export]
```

The live panel shows the fraction of the last 20 checks in this tab that needed recovery or review, separately for Python and browser checks. Simulations and the current check are excluded. This is a descriptive rate, not a forecast. Expand the synthetic estimates to compare the demo models. Analytics includes tests, so filter by source before interpreting results. Recovery rate divides recovered calls by recovered plus review cases. A replay has no measured network latency.

## Try a real tool call

Use Live agent with a public, unscoped npm name such as express. Inspect the verified version, then select the wrong-package test. The first response is deliberately invalid. The browser discards it and makes a real read from jsDelivr. Try permission denied to see a hard stop. The inspector checks identity and version format only. A mirror can lag npm. No dependencies are installed. A blocked network, missing package or unavailable backup can prevent a result.

Select Live registry for browser reads. The default Python mode calls FastAPI on Render. Normal runs feed subsequent risk estimates. Fault injection stays out of that baseline. Export up to 100 session traces before refreshing. Only use public names. The providers see requests and your network address.

Eight curated guides are stored as TF-IDF vectors in an in-memory SQLite table and exported for exact cosine retrieval. The optional SmolLM2-135M-Instruct ONNX Q4 worker uses Transformers.js and downloads about 205 MB from Hugging Face and jsDelivr on first use. Only an exact sentence from retrieved guidance is displayed. Slow, offline or low-memory devices can use the runbook without inference. Generated output never controls repairs.

## Recovery lab

Switch to Recovery lab for a read-only inventory agent. Run a transient timeout, then a persistent outage. Both use the same retry policy. Only a verified stock value counts as recovery.

## Run locally

Use Python 3.12 in a fresh virtual environment. From the repository root run

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn app:app --port 7860
```

For an actual read run `python package_agent.py express` or GET /packages/express on the local API. For the public browser UI run `python export_demo.py` followed by `python -m http.server 8080 --directory site --bind 127.0.0.1`. Use PUBLIC_DEMO=1 for a shared preview. Keep unrestricted development instances on localhost.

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

## Deployment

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

Pass zero-argument callables for primary and replica. The first prediction is None. Later calls score recent latency, last retry count and fault frequency using synthetic models. This is advisory only. For built-in TimeoutError or ConnectionError, a single repair is chosen by smoothed success rate over the last 20 calls for the same tool and fault. Invalid values can only use the replica. Other exceptions propagate. The SQLite telemetry.db file retains timing, label, exception class, action and outcome locally. Rotate it as needed. Run python -m unittest -v to exercise the feedback loop. The hosted UI executes browser tools independently of this Python adapter.


## Evaluation and limitations

Run `python benchmark.py` for [retrieval and recovery checks](benchmark.txt). The hand-authored probes include a missed paraphrase, 'request took too long'. The 28-case mock HTTP grid tests identity mismatch, timeout, gateway failure, rate limits and access refusal. The 21 escalations include repeated stop cases with different unused second responses. These checks measure policy behavior, not reliability on real traffic.

To test the exported UI, install Playwright and Chrome, export the site and run `python browser_check.py`. Set CHROME_BIN for a nonstandard browser path. CI checks desktop Chrome at mobile width with controlled responses, then checks the public site with live npm and jsDelivr reads. The optional model is outside CI. No production uptime, model accuracy or cross-browser guarantee is implied.

## Python web service

[Deploy this repo to Render](https://render.com/deploy?repo=https://github.com/suhani2112/AgentMedic-AI)

The included render.yaml requests a free Docker web service, checks /health and disables automatic redeploys. Review your workspace limits before deploying. Open the resulting service root to run the Python lookup or LangGraph lab. Check /docs for the API. This deployment is independent of the static Space.

PUBLIC_DEMO=1 keeps simulation history in the current tab, disables Ollama calls and caps application requests to 60 per minute across the process. The read-only package endpoint uses shared recent timing and fault telemetry. SQLite keeps up to 5,000 monitor records on ephemeral storage. Public package names appear in HTTP paths. The public Python endpoints require no login and have no production SLA.

## Private cloud history

Both dashboards have an optional Supabase account panel. Confirm your email and sign in, then explicitly enable saving. Only new checks are sent. The separate training checkbox flags future live Python or browser checks for a private JSON export. It does not train a model or publish a dataset. Cloud history shows the most recent 200 rows. Delete individual records from that panel. Clearing local analytics does not delete cloud rows. Signing out does not clear local analytics on shared devices.

Guest mode and the static Space do not require authentication. Tokens stay in tab memory. Sign in again after refresh. Only the Supabase publishable key belongs in the client. Row-level policies isolate user records. Labels can include public package names. Use public test inputs only.

For an independent deployment, create your own Supabase project, apply both migrations in supabase/migrations, set the Auth site URL to the deployment origin, and replace the project URL, publishable key and origin guard in cloud.html and dashboard.py. Never use a service-role key in the browser. CI exercises the opt-ins with mocked network responses and no real accounts.

### Cross-device document sync

In **Agent studio → Document Q&A**, choose Semantic, enable local storage and run a query. Verify the saved collection before uploading. Under **Private cloud history → Private document sync**, upload the saved snapshot. This sends extracted text, names and embeddings to Supabase, separate from analytics. No original file bytes are sent. Storage is account-scoped, not end-to-end encrypted. One snapshot per account, up to 4 MB of serialized database JSON. On a second device, sign in, restore and load the saved document. Restoring overwrites local saved data. Cloud and local deletion are independent. Clear both local storage and open inputs on shared devices.

## Personal training experiment

For real SDK history, call `export_runs("runs.json", agent="parser")` with your monitored agent name. In Training, choose **Training JSON** and load that single-agent file. Use production observations only and exclude test runs before collection. The SDK comparison orders events by SQLite ID, including calls in the same millisecond. Its next estimate stays in the comparison table and never controls npm checks or retries.


Open Training and choose one source. For a local session turn on collection and use Live agent. For Render's private history, sign in, enable both checkboxes in Private cloud history and select Flagged cloud runs. You can also load your own exported training JSON. Imported rows are user-supplied and cannot establish provenance. No training file is sent to a backend.

The target is a first-read incident (Recovered or Review), including policy stops and unavailable packages. This is broader than an infrastructure outage. The in-tab logistic regression uses log mean latency, last retry indicator and incident frequency over five preceding same-source reads. Standardization fits only older training examples. The newest 25% of examples are held out chronologically and compared with a constant training event rate using Brier loss.

Minimums of 60 reads, five examples of each class in training and three of each in evaluation are exploratory safeguards, not a reliability guarantee. The UI displays a separate personal estimate on matching live reads only after lower holdout loss. The model stays in memory, resets on page reload and cannot change repair policy. After a qualifying fit, the Training tab also compares each subsequent matching pre-call forecast with the actual outcome and the fitted constant baseline. These prospective Brier scores reset when the model changes or the page reloads. Synthetic models remain separate. Offline tests use constructed sequences, not empirical evidence of accuracy.

### Prospective evaluation · v1.0

On 31 December 2026 the existing models were evaluated on 80 further live npm metadata requests. The same packages were queried in a new order (seed 2027), with a fresh monitor and no injected failures. The model weights and reference median came from the original experiment. No new outcomes were used for fitting. This tests later reads on the same package set, not generalization to new services.

| Next-call duration forecast | Mean absolute error on 75 later calls |
| --- | ---: |
| Training median | 46.89 ms |
| Rolling median of five | 48.97 ms |
| Ridge regression | 51.52 ms |
| Previous duration | 53.79 ms |

The first five calls initialized the latency window. The training median outperformed Ridge by 4.63 ms on this batch, reversing the earlier holdout result. Prefer the simpler reference for this workload. Durations include client and monitoring overhead. Network conditions and caching can materially affect results.

The incident models used the first read for context and scored the next 79 before execution. All succeeded on the first attempt. Brier losses were 0.009193 for logistic regression, 0.007680 for the neural network and 0 for the all-healthy historical rate. This measures false alarms on successful reads only. Without positive examples, recall and ROC AUC are undefined. No production failure-detection claim follows from these results.

[Recorded predictions and outcomes](field_reads.jsonl) · [Machine-readable report](field_report.json) · [Evaluation code](field_eval.py)

Run `python field_eval.py --check` for offline verification. It recomputes timing forecasts using only earlier observations and scores recorded pre-call probabilities. To collect another batch in a separate working directory, copy public_reads.json there and run the original script by absolute path with `--collect`. Existing field data is never overwritten by collection. Run without arguments there to produce a new summary.

### Earlier evaluation on public package reads

The Training tab also reports an independent timing experiment. The 80 sequential public npm reads in public_reads.json all passed on the first attempt. No incident classifier was fitted to these observations. Training flags and private user logs are never used for the public report.

Run `python latency.py` to reproduce the timing report. Five preceding observations supply log-latency features for each target. A standardized ridge regression fits log duration on 56 examples and forecasts the final 19 in order. Mean absolute error was 36.74 ms against 40.92 ms for the training median. This small batch is sensitive to network, proxy and cache effects. It is not a production reliability estimate. To recreate collection independently, run collect_public.py in a separate working directory with no existing public_reads.json. It requests public metadata and never installs packages.

For personal incident estimates, Training offers opt-in automatic evaluation. It runs when the selected dataset qualifies and subsequently after 20 new eligible read updates in the open tab. Refreshing ends automatic evaluation. The app does not send extra network requests to create incidents or silently train in the background.
