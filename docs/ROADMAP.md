# ExcelRAG — Build Roadmap (TDD)

Each phase ends with a **demoable increment** and a green CI. The work inside a phase follows red → green → refactor, in the listed order: tests first, then code. See [SPEC.md](SPEC.md) for details.

Rough effort assumes one developer working part-time: ~8–10 weeks to v1.

---

## Phase 0 — Foundations (2–3 days)
- [ ] `git init`, monorepo skeleton (SPEC §15), `uv` project, ruff/mypy/pre-commit, Makefile
- [ ] `infra/docker-compose.yml`: `paradedb/paradedb` (pgvector + pg_search), api, worker
- [ ] **Spike** (time-boxed, 0.5 day): confirm that `pg_search` BM25 + pgvector filtered HNSW (`hnsw.iterative_scan`) work together in one SQL query, and pin the image version. Write ADR-002 with the result
- [ ] pydantic-settings config, structlog, OTel bootstrap (console exporter first)
- [ ] CI: lint, mypy, pytest unit (empty passes)
- [ ] `FakeLLM`, `FakeEmbedder` (hash → deterministic unit vector), `FakeReranker` test doubles

**Exit**: `make dev` boots the stack; `/healthz` passes; CI is green.

## Phase 1 — Synthetic data generator + eval skeleton (3–4 days)
Eval comes early, so every later phase is measured.
- [ ] Tests: generator is deterministic for a seed; GSTINs pass the checksum; ground-truth totals equal pandas sums over the written file
- [ ] `data/synth/generator.py`: GST sales, inventory and ledger workbooks + messiness knobs (Hindi headers, merged cells, multi-table, totals rows, v1/v2, restricted sheet, injection cell)
- [ ] Question templates → `questions.v1.jsonl` (start with ~60 questions, grow to ~150 by Phase 6)
- [ ] `eval/metrics/retrieval.py`: tests first (golden: reproduce Slide 15's 0.58 and 3 of 6), recall@k, coverage, MRR via row-range overlap
- [ ] `eval/runner.py` CLI that accepts any `QueryService`-like callable

**Exit**: `make synth && make eval` runs end-to-end against a stub pipeline.

## Phase 2 — Ingestion (5–6 days)
Order (each one tests-first):
1. [ ] `normalize/numbers_inr.py`: table-driven + Hypothesis round-trip
2. [ ] `normalize/dates.py`: Excel serials, DD/MM preference, FY/quarter periods, ambiguity flag
3. [ ] `normalize/identifiers.py`: GSTIN (structure + checksum + state), HSN, PAN, invoice patterns
4. [ ] `normalize/columns_i18n.py` + `lexicon/columns.yaml`: Hindi/Hinglish/English → canonical
5. [ ] `merged_cells.py`: expansion against hand-made fixture xlsx files
6. [ ] `segmenter.py`: multiple tables per sheet, title rows, totals rows
7. [ ] `header_detect.py`: single and multi-row headers, confidence score
8. [ ] `profiler.py`: schema card, join hints
9. [ ] `pipeline.py`: workbook → `ParsedWorkbook` (pure, no DB)

**Exit**: `excelrag inspect file.xlsx` prints the schema cards for all synth + nasty fixtures; all of them snapshot-tested.

## Phase 3 — Chunking + indexing (4–5 days)
- [ ] `chunking/render.py` + `row_group.py`: snapshot tests for rendered text; property tests for the invariants (SPEC §5)
- [ ] DB models + Alembic migration (chunks, HNSW, BM25 index, workbooks, jobs)
- [ ] `indexing/embedder.py` (bge-m3, batched, normalized) behind a Protocol
- [ ] `indexing/repository.py`: upsert chunks; **integration tests** with testcontainers
- [ ] `versioning.py`: new version flips `is_current` atomically; incremental re-embed by `content_hash` (test: re-upload with 1 changed row → 1–2 chunks re-embedded)
- [ ] Postgres job queue + worker; `POST /v1/workbooks` returns 202

**Exit**: uploading a synth workbook via the API produces searchable chunks; the version 2 upload retires v1.

## Phase 4 — Retrieval (4–5 days)
- [ ] `rrf.py`: golden test from Slide 10, plus properties
- [ ] `filters.py`: SQL filter builder; **integration test**: ACL never leaks, k always filled, `is_current` respected
- [ ] `keyword_index.py` (pg_search, with a `codes` boost) and `vector_index.py`; concurrent hybrid in `hybrid.py`
- [ ] `rerank.py` (bge-reranker-v2-m3) with timeout fallback
- [ ] Query-side normalizer reuse (codes, ₹, Devanagari digits)
- [ ] `/v1/query?debug=true` returns per-stage rankings
- [ ] **Run ablations A0–A3** on the retrieval metrics. First real numbers go in `docs/eval-reports/`

**Exit**: exact-code hit@1 ≥ 0.9 on synth; the debug output shows all four stages.

## Phase 5 — Generation, grounding, decline (4–5 days)
- [ ] `prompt.py`: snapshot test of the assembled prompt (sources carry sheet/rows/version)
- [ ] `llm/anthropic_client.py` with structured output; usage → cost via `pricing.yaml`
- [ ] `verify.py`: citation existence + numeric presence (normalized); tests for pass, fail, regenerate and decline paths using `FakeLLM`
- [ ] `decline.py`: thresholds wired to config; tuned on the eval set later
- [ ] Injection trap tests
- [ ] SSE streaming endpoint (`route → sources → token* → verified → done`)

**Exit**: cited, verified answers for lookup questions; unanswerable questions are declined; Ragas triad metrics are added to the runner.

## Phase 6 — Router + SQL tool (5–6 days)
- [ ] `heuristics.py` + `router.py`: route accuracy is tested on labelled questions (FakeLLM + cassettes)
- [ ] `tools/sql/guard.py` **first**: a large table of malicious and edge SQL must be rejected (DDL, `COPY`, `read_csv`, `ATTACH`, multi-statement, comment tricks); valid SELECTs pass with an injected LIMIT
- [ ] `catalog.py`: Parquet snapshots per sheet at ingest; per-request DuckDB views limited to permitted, current tables
- [ ] `generator.py`: schema-card prompt, one repair loop
- [ ] `executor.py`: timeout, memory cap, external access off, provenance `row_number`
- [ ] HYBRID route merges SQL result + chunks into one prompt
- [ ] Grow the eval set to ~150; **run A4/A5**

**Exit**: aggregation exact-match ≥ 0.85; the full ablation table A0–A5 exists.

## Phase 7 — Observability + eval hardening (3–4 days)
- [ ] OTel spans on every stage with GenAI attributes; OTLP → Langfuse; PII redaction processor (tested)
- [ ] Eval runner pushes scores to Langfuse and links trace ids; `make eval-compare A B` prints the per-question diff
- [ ] **Judge calibration**: hand-label 50 answers, compute κ per metric, document the result
- [ ] CI smoke-eval gate (20 questions, recorded cassettes for determinism + an optional live job on demand)
- [ ] Ingestion throughput and latency benchmarks (p50/p95 per stage)

**Exit**: one Langfuse trace shows the full waterfall with tokens and cost; the CI gate blocks a deliberately broken change.

## Phase 8 — Frontend (6–8 days, can overlap Phases 5–7)
- [ ] Vite + React + TS + Tailwind/shadcn; `openapi-typescript` client; MSW mocks
- [ ] Workbooks page (upload, progress, versions, schema card)
- [ ] Ask page (streaming, citation chips → sheet preview with highlighted rows, SQL block, feedback)
- [ ] Retrieval debugger (4-column ranks)
- [ ] Evals dashboard (ablation chart, per-category table, run diff, failure-stage breakdown)
- [ ] Playwright e2e: upload → ask code question → citation highlights the right row

**Exit**: a recorded demo GIF for the README.

## Phase 9 — Polish & extras (rolling)
- [ ] README: architecture diagram, **ablation table with real X → Y**, how to run, design decisions
- [ ] Data-quality report on upload (SPEC §19.7)
- [ ] Semantic cache with numeric guard (§19.8)
- [ ] Feedback → eval promotion (§19.6)
- [ ] MCP server (§19.10)
- [ ] Agentic multi-step route (stretch)

---

## Filling the resume placeholders
- **[N]** = final size of `questions.v1.jsonl` (target ~150).
- **[X]% → [Y]%** = end-to-end success of **A0 → A5** on the full set, from `docs/eval-reports/`. Also report the per-component deltas (e.g. "hybrid + rerank lifted exact-code hit@1 from a% to b%"). Use only measured numbers, with the eval report linked from the README.

## Definition of done (per feature)
1. Tests were written first and pass; coverage gate met.
2. Spans and metrics emitted.
3. Eval smoke gate shows no regression.
4. SPEC/ADR updated if behaviour changed.
