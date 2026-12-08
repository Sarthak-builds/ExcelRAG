# ExcelRAG — Project Overview

## Summary
ExcelRAG answers questions about business spreadsheets (GST invoices, inventory, ledgers). Answers cite the sheet and rows. Lookup questions use hybrid search. Aggregate questions use a safe text-to-SQL tool. The system declines when the data has no answer. A labelled eval set measures every component.

Second purpose: a learning project. Each layer teaches one RAG concept from the course (*1-Hour RAG Crash Course*, Mukul Raina). See `architecture.md` §0.

## Problem
- Business data lives in messy Excel files: merged cells, Hindi/English headers, ₹ lakh/crore formats, many sheets.
- Vector-only RAG misses exact codes (GSTIN, invoice no.) and cannot add numbers.
- LLMs invent numbers. Users need a source for each figure.

## Target user
Finance or operations staff of an Indian SME, and their accountant. They ask in English, Hindi or Hinglish.

## Goals
1. Upload multi-sheet `.xlsx` / `.xls` / `.csv` and ask questions.
2. Lookup questions → cited answers (sheet + Excel rows).
3. Aggregate questions → SQL + result, with provenance.
4. Decline when no answer. Never show rows the user may not see.
5. Prove each component's value with ablations (numbers, not claims).
6. Trace each query per stage: latency, tokens, cost.

## Success criteria
Values are filled from eval runs only (`docs/eval-reports/`).

| Metric | Target |
|---|---|
| Retrieval recall@5 (lookup) | ≥ 0.90 |
| Full evidence coverage@5 | ≥ 0.85 |
| Exact-code hit@1 | ≥ 0.95 |
| Aggregate numeric exact match | ≥ 0.90 |
| Decline F1 | ≥ 0.85 |
| Restricted-content leaks | 0 (hard gate) |
| End-to-end success | A0 [X]% → A5 [Y]% |
| Eval set size | [N] ≈ 150 questions (v1 = 30 in Phase 1; grows to 150 by Phase 7) |
| p95 lookup latency without generation | < 600 ms |
| p95 time to first token | < 2.5 s |

## Core user flows
1. **Upload**: choose a file and access groups → ingest progress → schema card per sheet.
2. **Lookup question**: "Which supplier has GSTIN 27AAPFU0939F1ZV?" → streamed answer + citation chips.
3. **Aggregate question**: "Total IGST in Q2 FY24-25 from Karnataka?" → answer + SQL + result table.
4. **Open citation**: click a chip → sheet preview with the cited rows highlighted.
5. **Unanswerable question**: → clear decline with the reason.
6. **Run eval** (admin): choose ablation → metrics, run diff, failure stages, trace links.

## Phases (build order: layer by layer)
| # | Phase | Spec |
|---|---|---|
| 0 | Foundations | `feature-specs/00-foundations.md` |
| 1 | Synthetic data + eval skeleton | `feature-specs/01-synthetic-data-and-eval.md` |
| 2 | Ingestion | `feature-specs/02-ingestion.md` |
| 3 | Chunking + indexing | `feature-specs/03-chunking-and-indexing.md` |
| 4 | Retrieval | `feature-specs/04-retrieval.md` (grilled) |
| 5 | Generation + grounding | `feature-specs/05-generation-and-grounding.md` (grilled) |
| 6 | Router + SQL tool | `feature-specs/06-router-and-sql-tool.md` (grilled) |
| 7 | Observability + eval hardening | `feature-specs/07-observability-and-eval-hardening.md` (draft) |
| 8 | Frontend | not written yet |
| 9 | Polish + extras | not written yet |

## Feature index
| Priority | Feature | Phase |
|---|---|---|
| P0 | Excel ingestion (merged cells, headers, Hindi columns, ₹/lakh/crore, GSTIN) | 2 |
| P0 | Row-group chunking + indexing + versioning | 3 |
| P0 | Hybrid retrieval + RRF + rerank + ACL filters | 4 |
| P0 | Grounded answers, citations, decline | 5 |
| P0 | Router + text-to-SQL | 6 |
| P0 | Eval harness + ablations A0–A5 | 1, 4–7 |
| P0 | Tracing (OTel → Langfuse) | 7 |
| P0 | UI: Workbooks, Ask, Evals | 8 |
| P1 | Retrieval debugger UI | 8 |
| P1 | Deterministic numeric verifier | 5 |
| P1 | Cross-sheet join hints | 2, 6 |
| P1 | Incremental re-index by content hash | 3 |
| P1 | Automatic failure-stage tagging | 7 |
| P1 | Feedback → eval-set promotion | 9 |
| P1 | Conversation memory (thread checkpoints, long-term preferences) | 10 |
| P1 | Reasoning plan before SQL/search (A5) | 10 |
| P1 | MCP server, read-only tools | 10 |
| P2 | Data-quality report on upload | 9 |
| P2 | Semantic cache with number/date guard | 9 |
| P2 | Hinglish transliteration for BM25 | 9 |
| P2 | Agentic multi-step route | 9 |
| P2 | Embedding-model shadow index | 9 |
| P2 | Connectors (Google Sheets, OneDrive, Tally) | v2 |

## Tech (one line per layer; details in `architecture.md` §1)
Python 3.12 + FastAPI · Postgres (pgvector + pg_search) · bge-m3 + bge-reranker-v2-m3 · Claude via own client · DuckDB + sqlglot · LangGraph (orchestration only) · Ragas · OpenTelemetry → Langfuse · React + Vite + TS.

## Scope
Cell values from `.xlsx`, `.xls`, `.csv`; English/Hindi/Hinglish; single region (India) formats; multi-tenant with access groups.

## Non-goals
- Editing or writing back to workbooks.
- Live sync with Google Sheets or Tally (v2).
- Charts and pivot tables as sources.
- Scanned or image tables (no OCR).
- Fine-tuning a model.
- Formula dependency graphs (lineage) and period/entity filters at retrieval (decided 2026-12-08; see `docs/research/excel-rag-sources.md`).
