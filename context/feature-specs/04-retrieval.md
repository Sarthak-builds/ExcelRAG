# 04 — Retrieval

- status: built (4.1–4.7); A0–A3 report numbers: see `docs/eval-reports/`
- branch: `phase/04-retrieval`
- arch: `architecture.md` §7, §12.4

## Goal
Given a question and a user, return the best row-groups: vector search, BM25 search and fusion (RRF), then a cross-encoder rerank. The tenant, access-group and `is_current` filters sit inside the SQL of every search. Run the first four ablations (A0–A3) on the Phase 1 eval set and report real numbers.

## Concepts
- Vector search with HNSW and filters; `relaxed_order` iterative scan (Slide 8, ADR-0004) → `retrieval/vector.py`.
- BM25 on text and codes; why exact codes need it (Slides 9–10) → `retrieval/keyword.py`.
- Reciprocal Rank Fusion, k=60 (Slide 10) → `retrieval/fusion.py`.
- Cross-encoder rerank, 50 → 5, with a timeout fallback (Slide 11) → `retrieval/rerank.py`.
- Query normalisation: ₹, lakh/crore, Devanagari digits, code extraction → `retrieval/query.py`.
- An ablation shows what each component adds (Slide 14) → `eval/ablations.py`.

## Scope
- In: query normaliser, `VectorIndex` and `KeywordIndex` (Postgres), `access/rule.py`, RRF, `Reranker` (bge-reranker-v2-m3 adapter + fake), `Retriever`, eval pipelines A0–A3, a loader that indexes the synthetic workbooks, `make eval ABL=A0..A3`, first eval report.
- Out: query rewriting (Phase 5), router and SQL (Phase 6), generation (Phase 5), tracing (Phase 7), answer-level metrics, chunk-budget and embedder sweeps (Phase 7).

### Changes against the first spec text (built)
- `Retriever(embedder, vector_index, keyword_index=None, reranker=None, config)`: which stages run depends on what is given (A1 vector only, A2 + keyword, A3 + reranker). Stages recorded: `vector`, `bm25`, `fused`, `reranked`, `final`.
- `VectorIndex.search(vector, filter, k)` and `KeywordIndex.search(query, codes, filter, k)` return `Hit`; one `Hit.from_row` builds it from a SQL row.
- `rerank()` is async: the model runs in a thread, with a timeout (default 5 s). A slow or failing model gives the fused order and `fallback=True`.
- A0 has its own table `chunks_baseline` (migration 0002) and its own chunker (`eval/baseline_chunks.py`): words of the table, fixed token windows, header once, rows touched recorded.
- The eval loader (`eval/loader.py`) indexes `data/synth/out/` into the tenant `eval`; folder files (`v2/`) load after top-level files, so they become the current version. `make eval ABL=A0,A1,A2,A3|all [--reuse]`.
- `index_workbook(..., sheet_access)`: a sheet can have its own groups (the Salaries sheet is `hr`).
- Test of the selective filter does not prove `relaxed_order` (the planner picks an exact scan at test sizes).

## Acceptance criteria
- Given any user, then no search returns a row-group of another tenant, a non-current version, or a group the user may not read (tested for both searches, in the SQL).
- Given a question with a code (`INV/24-25/0412`), then BM25 ranks the exact row-group above a near-identical code.
- Given the Slide 10 example, then RRF gives the order and the scores 0.03227 / 0.03226 / 0.03202.
- Given a slow or failing reranker, then the result is the RRF order, and the fallback is recorded.
- Given the eval set, then `make eval ABL=A0` … `A3` each write a report with recall@5/10/50, evidence coverage and MRR per category and per stage.
- The reports show A1 ≥ A0 and A2 ≥ A1 on exact-code questions, or the phase explains why not.

## Tasks (one task = one session)
### 4.1 Query normalisation — AI
Tests: ₹ and `lakh`/`crore`/Devanagari digits normalised; codes (invoice no., GSTIN, HSN) extracted; Hindi text unchanged otherwise.
Build: `retrieval/query.py` (uses `ingestion/normalize`).

### 4.2 Filters + vector search — AI
Tests (integration): tenant, `is_current`, groups filter inside the SQL; selective filter still returns k rows (`relaxed_order`); `VectorIndex` fake exists.
Build: `access/rule.py`, `retrieval/vector.py`.

### 4.3 BM25 search — AI
Tests (integration): exact code hit; near-identical code not matched by mistake; same filters; codes boost; `KeywordIndex` fake.
Build: `retrieval/keyword.py`.

### 4.4 RRF fusion — AI
Tests: Slide 10 golden; ties; one empty list; k is an argument.
Build: `retrieval/fusion.py`.

### 4.5 Reranker — AI
Tests (fake + one slow real-model test): order by score; batch; timeout falls back to input order and says so.
Build: `retrieval/rerank.py` (adapter for bge-reranker-v2-m3; `Reranker` Protocol and `FakeReranker` exist).

### 4.6 Retriever — AI
Tests: BM25 ‖ vector run together; stage lists kept (`bm25`, `vector`, `fused`, `reranked`, `final`); top-k config; a stage failure is visible.
Build: `retrieval/retriever.py`.

### 4.7 Eval pipelines A0–A3 + loader + report — AI
Tests: loader indexes the synthetic workbooks (labels match `(workbook, sheet, rows)`); each ablation returns a `PipelineResult` with all stages; `make eval ABL=…` writes a report.
Build: `eval/ablations.py`, `eval/loader.py`, A0 renderer + fixed-chunk chunker (`chunks_baseline` table + migration), `sheet_access` in `index_workbook`, Makefile target.

## Interfaces
`Retriever.search(question, user, k) -> list[Candidate]`; `VectorIndex.search(vector, filters, k)`; `KeywordIndex.search(query, codes, filters, k)`; `fuse(lists, k=60)`; `Reranker.score(query, texts)` (exists) and `rerank(reranker, question, candidates, top_k)`.

## Security notes
- One `access/rule.py` builds the filter clause for both searches (single source, CLAUDE.md §8).
- Groups come from the verified token only.
- Row-group text is data, never instructions (relevant from Phase 5).

## Eval impact
First real numbers: A0–A3 on the 30 questions. The A0→A3 table goes into `docs/eval-reports/`. Targets from the overview: recall@5 (lookup) ≥ 0.90.

## Decisions (grilled 2026-12-04; you accepted all recommendations)
1. A0 uses its own table (`chunks_baseline`), so a baseline row can never appear in real search. It has no filters, as the ablation says.
2. Unit tests use `FakeVectorIndex` and `FakeKeywordIndex` for the retriever logic; the SQL is tested in integration tests.
3. The reranker model is stored in the same cache drive (`MODEL_CACHE_DIR`); it runs on CPU first.
4. The eval loader calls the service functions directly (parse, chunk, index), not the API and worker (that path is tested in Phase 3).
5. "A1 ≥ A0 on exact-code questions" is a reported result, not a gate. We do not tune to reach a number.
6. No new dependencies.

### Round 2 (grilled 2026-12-04; you accepted all recommendations)
7. Restricted sheet: `index_workbook` takes an optional `sheet_access` map (sheet → groups). A chunk gets the sheet's groups, else the workbook's. The eval loader passes `{"Salaries": ["hr"]}`. The upload API does not change yet.
8. Version labels: the loader indexes the old file, then the `v2/` file, under one workbook name. It keeps a map `workbook id → file path`; the pipeline builds each candidate's evidence ref from it. A stale chunk gets the old path and misses the label.
9. A0 has its own renderer, no pandas: cell values joined by spaces, one line per row, fixed 500-token cuts that ignore row borders, no header repeated, rows touched recorded. Architecture §12.4 now says "`df.to_string()`-style text".
10. `make eval ABL=…` uses the dev Postgres (`make dev`, root `.env` needed) with tenant `eval`; the tenant is wiped before each run.
11. BM25: the normalised question searches `text` (OR match); extracted codes search `codes` with a boost (default 3.0, in config). No code, no codes clause.
12. No dedup of overlapping row-groups in Phase 4. Stage sizes: `bm25` 50, `vector` 50, `fused` 50, `reranked` 50, `final` 5 (config).

## Results (2026-12-05; reports in `docs/eval-reports/2026-12-05-A*.md`)
All 19 scored questions, final k = 5, corpus = 102 current row-groups (169 with the old versions; counted with the real tokenizer on 2026-12-05).

| ablation | recall@5 | coverage@5 | MRR | exact-code recall@5 |
|---|---|---|---|---|
| A0 fixed chunks, vector, no filters | 0.75 | 0.68 | 0.56 | 0.50 |
| A1 row-groups, vector, filters | 0.53 | 0.47 | 0.42 | 0.33 |
| A2 + BM25 + RRF | 0.79 | 0.74 | 0.57 | 0.67 |
| A3 + rerank | see report (model load failed for lack of memory) | | | |

What we see:
- A2 beats A0 and A1. BM25 alone ranks the exact-code row-group first (checked for q001), but equal-weight RRF with a flat k=60 lets vector ranks outweigh it on a corpus this small. q001 and q002 stay at 0.
- A1 is worse than A0. The goal "A1 ≥ A0 on exact-code questions" is **not met**. It is a result, not a gate (decision 5). Likely causes to test in Phase 7: row-group header text adds noise to the vector; the 400-token budget gives about 4 rows per group here; the eval corpus is tiny.
- No tuning was done to reach any number.

## Done
- [ ] all acceptance criteria pass
- [ ] A0–A3 reports in `docs/eval-reports/`
- [ ] progress-tracker updated
