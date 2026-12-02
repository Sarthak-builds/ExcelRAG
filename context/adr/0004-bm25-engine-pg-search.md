---
status: accepted
---

# BM25 engine: pg_search on the pinned ParadeDB image

BM25 runs in Postgres with `pg_search`, from the image `paradedb/paradedb:0.27.1-pg16` (PostgreSQL 16.16, pg_search 0.27.1, pgvector 0.8.6). The `bm25s` in-process fallback from ADR-0001 is not needed now. It stays possible behind the `KeywordIndex` Protocol.

Measured in spike 0.3 (`infra/spikes/pg_search_pgvector.sql`, 20 000 rows, a group with 0.1 % of the rows):
- One SQL statement ran BM25 (`content ||| 'term'`, `pdb.score(id)`), vector search (`embedding <=> ...`) and the filter `access_groups && ARRAY[...]`, then fused the two lists. Every fused row was in the group.
- Vector search with the HNSW index and the selective filter returned **0 rows** with `hnsw.iterative_scan = off` and **10 rows** (k) with `relaxed_order`. So `relaxed_order` is required. The planner chose an exact scan by default, which is correct but does not scale.
- BM25 with the same selective filter and `LIMIT 10` returned 10 rows.
- The `whitespace` tokenizer (`content::pdb.whitespace`) kept `INV/24-25/00412` whole and matched it case-insensitively. A GSTIN matched in the same way.
- The whitespace tokenizer missed `INV/24-25/0412` when a comma followed it in the text (0 hits). The default tokenizer found it, but it also matched a different invoice that shares `INV/24-25` (a trap question).

## Decisions
- Code columns (invoice number, GSTIN, HSN) go in a separate BM25 field with the `whitespace` tokenizer. Prose goes in a field with the default tokenizer.
- Row-group rendering (Phase 3) must put codes between spaces, without trailing punctuation, so the whitespace tokenizer matches them. Phase 3 checks this with a test.
- Set `hnsw.iterative_scan = relaxed_order` for every filtered vector query.
- Pin the image tag. Move it only with a new spike run.

## Considered options
- `bm25s` in-process: no database coupling, but a second filter implementation. Not needed.
- Postgres `tsvector`: not real BM25 (ADR-0001). Rejected.

## Consequences
- pg_search changes between versions (`key_field` is deprecated since 0.26 and is a no-op). Index DDL lives in one place (Alembic migrations, Phase 2).
- Not measured: BM25 and vector latency at 10⁵–10⁶ rows. This waits for real data (Phase 3 onward).
