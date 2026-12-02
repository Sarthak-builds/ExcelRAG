---
status: accepted
---

# Postgres with pgvector and pg_search, not a dedicated vector database

Chunks, metadata, access groups, versions and jobs all live in one PostgreSQL 16 database (ParadeDB image): pgvector (HNSW) for vector search and pg_search for BM25. The main reason is security: the tenant, access-group and current-version filters must run *inside* both searches. With one database, both searches use the same SQL `WHERE` clause in one query, and the filter cannot drift between two systems. The scale (≈ 10⁵–10⁶ chunks) is well inside pgvector's range, and pgvector ≥ 0.8 iterative index scans fix the "filtered top-k returns fewer than k" problem.

## Considered options
- Qdrant / Weaviate / Pinecone + a separate BM25 engine: two stores, two filter implementations, sync jobs. Rejected at this scale.
- Postgres `tsvector` + `ts_rank`: not true BM25 (no IDF saturation), weaker on exact codes. Kept only as an emergency fallback.

## Consequences
- pg_search is young; its API can change. The Phase-0 spike pins the image version, and the `KeywordIndex` Protocol allows a `bm25s` in-process fallback. The BM25 engine gets its own ADR after the spike.
- Revisit if chunks pass ~10⁷ or filtered vector p95 > 50 ms.
