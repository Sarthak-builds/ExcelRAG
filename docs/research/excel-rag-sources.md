# Excel RAG: three outside sources compared with ExcelRAG

Read 2026-12-08. Purpose: check our design against public advice. This note holds no eval numbers of ours.

## Sources
| Source | Read? | Weight |
|---|---|---|
| Kaggle discussion 562910 ("LLM RAG Application for Excel") | No: the page is JavaScript and gave only its title | none |
| ajac-zero blog, "How to create accurate, fast RAG with Excel files" (2024-09-21) | Yes | a short tutorial; no eval |
| Daloopa blog, "RAG systems for financial tables" | Yes | vendor marketing; its accuracy figures (35 %, 88 % vs 62 %, 99.7 %) have no method and are not used here |

## Match
- SQL for exact answers, schema given to the model, clean column names: ADR-0002, `tools/sql/context.py`, `ingestion/snapshot.py` (`slug`).
- Tables kept whole: row-groups carry a header line, merged cells handled, overlap 1 row (`chunking/row_group.py`).
- Hybrid retrieval then rerank; exact codes by BM25 (`retrieval/`).
- Formulas: `has_formula` and `value_missing_formula` flags; a missing cached value is never invented (`ingestion/reader.py`).
- Full precision: the verifier needs each answer number in a cited source (`generation/verify.py`); money is `Decimal`.
- Audit: OpenTelemetry span per stage.

## Where we differ, on purpose
- The blog says "do not chunk Excel". That holds for queryable tables only. Lookups by code or text need retrieval, so we keep both paths and route between them (spec 06).
- The blog runs model SQL without a guard and has no eval. We have the guard, the access filter inside the views, a decline path and a labelled eval set.
- Daloopa's 0.6 text / 0.4 structure embedding weights have no stated basis. Not used. FinBERT is a sentiment model, not an embedder; we use bge-m3.

## Gaps found and the decision
| Gap | Decision (2026-12-08) |
|---|---|
| Formula dependency graph (lineage) | Left out. Not needed for GST, inventory and ledger data. |
| Period / entity filter at retrieval | Left out. Dates are handled by SQL for totals. |
| Chunk size vs the 512–1024 token advice | Not changed. Tune with the eval, not with an article. |

Biggest open gap, unchanged: no end-to-end answer eval numbers (needs `ANTHROPIC_API_KEY`).
