# 03 — Chunking and Indexing

- status: built (3.1–3.7); the real-model test (`make test-slow`) and your review are open
- branch: `phase/03-chunking-and-indexing`
- arch: `architecture.md` §5, §6

## Goal
Turn a `ParsedWorkbook` into row-groups with contextual headers, embed them, and store them in Postgres with the vector and BM25 indexes, the access metadata and version handling. Uploads go through the API and a background worker.

## Concepts
- Chunk size, overlap and structure-aware chunks; tables keep the header row in every piece (Slides 4–5) → `chunking/row_group.py`.
- Contextual header: each chunk says where it comes from (Slide 5) → `chunking/render.py`.
- Embeddings: same model for query and chunk, normalized vectors, HNSW (Slides 7–8) → `indexing/embedder.py`, `vector_index.py`.
- Metadata and access control stored next to the text (Slide 6) → chunk record.
- Stale versions: effective dates and retiring old versions (Slide 13) → `indexing/versioning.py`.

## Scope
- In: rendering, row-grouping, embedder (bge-m3), DB models + migration, repository, versioning, incremental re-embed, job queue + worker, `POST /v1/workbooks`.
- Out: search and ranking (Phase 4).

## Decisions (grilled 2026-12-03; you accepted all recommendations)
1. Database code is tested against a real ParadeDB container (testcontainers, marker `integration`, `make test-int`, own CI job). Unit tests stay free of Docker.
2. The real bge-m3 model is behind `Embedder`; unit and integration tests use `FakeEmbedder(1024)`. The real model has its own slow tests (`make test-slow`); put `MODEL_CACHE_DIR` on a drive with 3+ GB free.
3. Tokens are counted with the bge-m3 tokenizer (`HfTokenCounter`) behind `TokenCounter`; unit tests use `WhitespaceCounter`.
4. Identity: dev-only JWT (ADR-0006). Groups come from the verified token; the form field `access_groups` must be a subset of them (else 403).
5. The same SHA-256 (same tenant and name) uploaded again returns the existing workbook, HTTP 200.
6. Hidden sheets and hidden cells are left out by default (`include_hidden` option). Hidden is not a security label.
7. Totals rows stay in the text, marked `Row N [total]`.
8. `—` marks an empty CGST/SGST/IGST cell only when another tax cell or the total in the row has a value.
9. Uploads are saved as `<UPLOAD_DIR>/<sha256><ext>`.
10. New dependencies: `alembic`, `pgvector`, `tokenizers`, `sentence-transformers`, `torch` (direct, so Linux takes the CPU build), `python-multipart`, `pyjwt`; dev `testcontainers`, `pytest-cov`.
11. Job queue in Postgres (ADR-0007).

### Changes against the first spec text (built)
- `build_row_groups(table, context, *, counter, budget, overlap, group_by, include_hidden)`: the header needs the workbook and sheet name (`ChunkContext`). `chunk_workbook` runs it for every table.
- The header has no `Period`, `Version` or "of N" text, so an unchanged row-group keeps its hash across versions (incremental re-embed).
- `Versioning.publish` is `indexing.versioning.publish(session, workbook_id)`; `index_workbook` does embed, store and publish. `Repository.upsert(tenant_id, workbook_id, records)` refuses another tenant's workbook.
- No `sheets` table yet (the SQL tool needs it in Phase 6).
- Windows: psycopg async needs the selector event loop (`workers/__main__.py` and the integration `conftest.py` set it). Run the API in Docker (`make dev`) on Windows.

## Acceptance criteria
- Given any parsed table, then every data row is in ≥ 1 row-group, every row-group starts with the contextual header, and no row-group exceeds the token budget (except one split row).
- Given a row-group, then its cited Excel row range equals the rows in its text.
- Given an upload via the API, then the response is 202 and the worker makes the chunks searchable (status `ready`).
- Given a second upload of the same workbook with one changed row, then a new version is current, the old version has `is_current=false` and `effective_to` set in the same transaction, and only 1–2 row-groups are embedded again.
- Given chunk records, then each has tenant, access groups, version, dates, sheet, rows, codes, content hash.

## Tasks (one task = one session)
### 3.1 Row rendering — AI
Tests: `key: value` line per row; empty cells omitted; `—` for meaningful empty tax columns; display values used; snapshot per fixture.
Build: `chunking/render.py`.

### 3.2 Row-grouping — AI
Tests (Hypothesis for invariants): every row covered; header present; ≤ budget; 1-row overlap; overlong row split by columns; group-by boundary option.
Build: `chunking/row_group.py`, `chunking/tokens.py`.

### 3.3 Embedder — AI
Tests (fake + one marked slow test with the real model): batch order kept; unit length; same text → same vector; query vs passage mode if the model needs it.
Build: `indexing/embedder.py` (bge-m3).

### 3.4 DB models + migration — AI
Tests (integration, testcontainers): migration up/down; HNSW and BM25 indexes exist; GIN on access groups.
Build: `db/models.py`, `db/session.py`, Alembic migration.

### 3.5 Repository — AI
Tests (integration): upsert by content hash; tenant isolation on write; bulk insert of 10k row-groups < budget.
Build: `indexing/repository.py`.

### 3.6 Versioning + incremental re-embed — AI
Tests (integration): atomic current-version flip; `effective_to` set; unchanged hashes reuse embeddings; failed indexing leaves old version current.
Build: `indexing/versioning.py`.

### 3.7 Job queue, worker, upload API — AI
Tests: 202 + job id; worker picks a job with SKIP LOCKED; retry with attempts; 413/415 errors; status endpoint.
Build: `workers/queue.py`, `workers/ingest_worker.py`, `api/routers/workbooks.py`, `services/ingest_service.py`.

## Interfaces
`build_row_groups(table, budget, overlap) -> list[RowGroup]`; `Repository.upsert(row_groups, embeddings)`; `Versioning.publish(workbook_id, new_version)`.

## Security notes
- Tenant and access groups come from the authenticated uploader + form field, validated against the user's groups.
- Upload checks from Phase 2 run before the job is queued.

## Eval impact
Enables baselines: A0 (fixed chunks, vector only) and A1 (row-groups). Both run at the start of Phase 4.

## Done
- [x] all acceptance criteria pass (unit + integration tests; real-model test open)
- [x] integration job enabled in CI
- [x] progress-tracker updated
