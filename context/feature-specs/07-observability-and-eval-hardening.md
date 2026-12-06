# 07 — Observability and Eval Hardening

- status: grill round 1 done (2026-12-05, answers assumed); round 2 open
- branch: `phase/07-observability-and-eval-hardening`
- arch: `architecture.md` §9, §12, §13

## Goal
See what the system does (traces with cost and stage timings, no private text by default) and trust the numbers it reports (a bigger eval set, a calibrated judge, failure stages, run diffs, a CI gate). Close the open tuning questions with data: the decline threshold τ, the chunk budget, the rerank k.

## Concepts
- Traces, spans and attributes; why prompt text is off by default (privacy) → `core/telemetry.py`, `observability/`.
- Redaction before export (phone, email, PAN, GSTIN) → `observability/redact.py`.
- Cost per query from the price file → `llm/pricing.toml`.
- The RAG triad (context relevance, groundedness, answer relevance), an LLM judge from a different model family, and calibration against human labels (Cohen's κ) (Slide 16) → `eval/judge.py`.
- Failure-stage tagging: where was the evidence lost? (Slide 14) → `eval/failure_stage.py`.
- A test set that grows by traps, not by size alone → `data/eval/questions.v2.jsonl`.
- A gate in CI: no metric falls more than 3 points; leaks are 0 → `eval/gate.py`.

## Scope
- In: tracer setup and span helpers, redaction, spans on query and ingest, trace id in logs, a trace viewer decision, failure-stage tagging, run diff (`make eval-compare`), eval set v2 (about 150 questions), LLM judge and RAG-triad metrics, human labels file and κ, sweeps (chunk budget, rerank k), τ tuning for decline, CI smoke gate, ablation A5 (full system).
- Out: the UI (Phase 8), feedback → eval promotion and the semantic cache (Phase 9), multi-step agent route (Phase 9).

## Acceptance criteria
- Given a query, then one trace shows spans for route, retrieve (bm25, vector, rrf), rerank, sql (generate, guard, execute), prompt, llm and verify, with model, tokens and cost.
- Given default settings, then no span holds a prompt, a cell value or a question text; with `TRACE_CONTENT=true` they appear, with phone, email, PAN and GSTIN redacted.
- Given any log line in a request, then it carries the `trace_id`.
- Given an eval run, then every failed question has a failure stage (retrieval, ranking, routing, sql, generation, decline) set by rules, not by a model.
- Given two runs, then `make eval-compare A=… B=…` lists the questions that got fixed and the ones that broke.
- Given the judge and 50 human labels, then κ is reported per judge metric, and a judge metric appears in reports only when κ ≥ 0.6.
- Given the CI gate, then a run where recall drops by more than 3 points, or any leak occurs, fails the build.
- τ, the chunk budget and the rerank k are each chosen with a report that shows the sweep.

## Tasks (one task = one session)
### 7.1 Tracer, redaction, content switch — AI
Tests: spans export to an in-memory exporter; attributes follow the GenAI names; redaction removes phone, email, PAN, GSTIN; content is absent unless `TRACE_CONTENT=true`.
Build: `observability/tracing.py`, `observability/redact.py`, `core/telemetry.py` (extended).

### 7.2 Instrument ingest and query — AI
Tests: a query through `QueryService` with fakes yields the expected span tree; cost attribute equals tokens × price; `trace_id` is in the log record.
Build: spans in `services/`, `retrieval/`, `tools/sql/`, `generation/` through one helper (no OTel types in business code beyond the helper).

### 7.3 Failure stage + run diff — AI
Tests: table of cases → stage (evidence not in top 50 = retrieval; in top 50, not in top 5 = ranking; wrong route = routing; SQL failed = sql; evidence present, answer wrong = generation); diff lists fixed and broken questions.
Build: `eval/failure_stage.py`, `eval/compare.py`, `make eval-compare`.

### 7.4 Eval set v2 — AI
Tests: generator produces ≥ 150 questions; every question has labelled evidence that exists in the data; categories and traps are balanced; the file is stable (same seed, same bytes); Hindi/Hinglish share ≥ 30 %.
Build: `synth/templates*.py` (more templates), `data/eval/questions.v2.jsonl`.

### 7.5 LLM judge + RAG triad + κ — AI
Tests (fake judge): prompts per metric; JSON score parsing; κ from labels; a metric is hidden when κ < 0.6.
Build: `eval/judge.py`, `eval/ragas_adapter.py` (if Ragas is approved), `eval/calibration.py`, `data/eval/human_labels.jsonl` (you label 50).

### 7.6 Sweeps + τ — AI (built 2026-12-07; real sweep and A5 run need real scores)
Tests: a sweep runs a list of configs and writes one table; τ is chosen on a train split and reported on a held-out split.
Build: `eval/sweeps.py`, `generation/decline.py` (τ from config).

### 7.7 CI gate + A5 — AI (built 2026-12-07; real sweep and A5 run need real scores)
Tests: gate passes equal runs, fails a 4-point drop, fails any leak; A5 pipeline = all filters, verifier and decline.
Build: `eval/gate.py`, `.github/workflows/ci.yml` job, `eval/ablations.py` (A5).

## Interfaces
`span(name, **attributes)` context manager; `tag_failure(question, result) -> FailureStage`; `compare(run_a, run_b) -> Diff`; `kappa(labels, judge_scores) -> float`; `gate(run, baseline) -> GateResult`.

## Security notes
- Traces hold no prompt, cell or question text unless `TRACE_CONTENT=true`; then redaction runs first.
- A hosted trace viewer sees whatever we export: choose the viewer with that in mind.
- The judge sees prompts and answers of synthetic data only; never real customer sheets.

## Eval impact
This phase decides how far any number can be trusted: v2 set, judge κ, held-out τ, gate. A5 becomes the baseline for later changes.

## Decisions (round 1, 2026-12-05; you answered "next", so my recommendations are taken as accepted. Say so if one is wrong.)
1. Trace viewer: Langfuse self-hosted as a compose profile; export is off unless `OTEL_EXPORTER_OTLP_ENDPOINT` is set. Console export stays the default.
2. No LangGraph in Phase 7: the plain function stays; spans give the same view.
3. The judge model and its API key are not set yet. Judge code is built and tested with a fake judge; judge metrics stay off in reports until a key and 50 human labels exist.
4. No Ragas: our own judge prompts for context relevance, groundedness and answer relevance.
5. Eval set v2: generated (exact ground truth) plus 20 hand-written Hinglish questions that you review.
6. CI gate: runs on replayed replies and a small fixture corpus; the full run stays local.
7. A labelling file and a small CLI show one answer at a time for your 50 labels.
8. Sweeps run in smaller batches first (memory).

## Done
- [ ] all acceptance criteria pass
- [ ] sweep and A5 reports in `docs/eval-reports/`
- [ ] progress-tracker updated
