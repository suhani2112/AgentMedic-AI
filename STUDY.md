# AgentMedic AI | Engineering study

## Question

How can a tool-using system recover from invalid responses while preserving explicit stop conditions and evidence for human review?

## Design

A bounded LangGraph workflow handles remote reads. Candidate repairs are ranked from prior verified outcomes with Laplace smoothing. Invalid evidence triggers review when no valid replacement exists. CSV, document retrieval and optional language-model inference run in the browser. An optional second stage ranks passages from an upstream agent response and checks that every proposed excerpt occurs in that response.

The semantic index stores 384-dimensional normalized MiniLM vectors. For a short document the query scans all vectors by dot product. A 0.32 similarity floor is a heuristic. Similarity can identify related passages without proving the truth of a claim. Generated reports accept exact source excerpts only. Users can save one local index and its plaintext in IndexedDB. No vector database server is required.

## Evidence

| Experiment | Observation | Interpretation |
|---|---|---|
| 28 controlled HTTP cases | 4 first-pass successes, 3 recoveries, 21 expected stops | Checks the decision policy under scripted inputs |
| 21 runbook probes | 20 correct first matches | Limited lexical coverage |
| 1,000 synthetic test windows | AUROC 0.824 logistic, 0.826 neural | Synthetic discrimination only |
| 80 public reads | 0 first-call failures | No basis for training a real incident classifier |
| 19 held-out durations | 36.74 ms ridge MAE, 40.92 ms median MAE | A small chronological timing comparison |

## Limitations and next experiment

A recovered result may be stale. A relevant sentence may not answer the question. The default guest workflow does not preserve server-side learning across restarts. No current experiment establishes a production accuracy guarantee. A prospective study should separate sources and time periods, label unsupported answers independently, compare with a no-retry baseline and measure recovery, abstention and overhead per tool.

## Reproduction

Run python -m unittest, python benchmark.py, python model.py and python latency.py. Use python export_demo.py followed by python browser_check.py with Playwright and Chrome installed. See [the SDK guide](SDK.md) for the local instrumented example.
