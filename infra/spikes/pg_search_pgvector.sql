-- Spike 0.3: BM25 (pg_search) + vector (pgvector) + access-group filter in ONE query.
-- Throwaway script, not production code. Run:
--   docker exec -i excelrag-spike psql -U spike -d spike < infra/spikes/pg_search_pgvector.sql
-- Image: paradedb/paradedb:0.27.1-pg16

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_search;

DROP TABLE IF EXISTS items;
CREATE TABLE items (
    id int PRIMARY KEY,
    content text NOT NULL,
    access_groups text[] NOT NULL,
    embedding vector(8) NOT NULL
);

-- 20 000 rows. 20 rows (0.1 %) belong to the group 'rare': a selective filter.
-- Every row contains the common words "invoice customer"; each has its own code.
INSERT INTO items
SELECT i,
       'invoice customer INV/24-25/' || lpad(i::text, 5, '0') || ' amount ' || (i % 977),
       CASE WHEN i % 1000 = 0 THEN ARRAY['rare'] ELSE ARRAY['finance'] END,
       ARRAY[random(), random(), random(), random(), random(), random(), random(), random()]::vector
FROM generate_series(1, 20000) AS i;

-- whitespace tokenizer: keeps INV/24-25/0412 and GSTINs as single tokens.
CREATE INDEX items_bm25 ON items USING bm25 (id, (content::pdb.whitespace));
CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);
ANALYZE items;

\echo
\echo '=== CHECK 1: tokenizer keeps an exact invoice code (expect 1 row: id 412) ==='
SELECT id FROM items WHERE content ||| 'INV/24-25/00412';

\echo
\echo '=== CHECK 2: vector search, selective filter, k=10 ==='
-- The planner picks an exact scan for a selective filter. Force the HNSW index to test it.
SET enable_seqscan = off;
SET enable_bitmapscan = off;
\echo '--- iterative_scan OFF (expect 0 rows: HNSW sees 40 candidates, none are in the group)'
SET hnsw.iterative_scan = off;
SELECT count(*) AS rows_returned FROM (
    SELECT id FROM items WHERE access_groups && ARRAY['rare']
    ORDER BY embedding <=> '[0.5,0.5,0.5,0.5,0.5,0.5,0.5,0.5]' LIMIT 10) q;
\echo '--- iterative_scan relaxed_order (expect 10 rows)'
SET hnsw.iterative_scan = relaxed_order;
SELECT count(*) AS rows_returned FROM (
    SELECT id FROM items WHERE access_groups && ARRAY['rare']
    ORDER BY embedding <=> '[0.5,0.5,0.5,0.5,0.5,0.5,0.5,0.5]' LIMIT 10) q;

RESET enable_seqscan;
RESET enable_bitmapscan;

\echo
\echo '=== CHECK 3: BM25 search, selective filter, k=10 (term matches all 20 000 rows) ==='
SELECT count(*) AS rows_returned FROM (
    SELECT id, pdb.score(id) FROM items
    WHERE content ||| 'invoice' AND access_groups && ARRAY['rare']
    ORDER BY pdb.score(id) DESC LIMIT 10) q;

\echo
\echo '=== CHECK 4: one query, BM25 + vector + filter, fused by rank (RRF k=60) ==='
WITH bm25 AS (
    SELECT id, row_number() OVER (ORDER BY pdb.score(id) DESC) AS rnk
    FROM items
    WHERE content ||| 'invoice' AND access_groups && ARRAY['rare']
    ORDER BY pdb.score(id) DESC LIMIT 10
), vec AS (
    SELECT id, row_number() OVER (ORDER BY embedding <=> '[0.5,0.5,0.5,0.5,0.5,0.5,0.5,0.5]') AS rnk
    FROM items
    WHERE access_groups && ARRAY['rare']
    ORDER BY embedding <=> '[0.5,0.5,0.5,0.5,0.5,0.5,0.5,0.5]' LIMIT 10
)
SELECT count(*) AS fused_rows,
       bool_and(i.access_groups && ARRAY['rare']) AS all_rows_in_group
FROM (
    SELECT coalesce(b.id, v.id) AS id,
           coalesce(1.0 / (60 + b.rnk), 0) + coalesce(1.0 / (60 + v.rnk), 0) AS rrf
    FROM bm25 b FULL JOIN vec v ON b.id = v.id
) f JOIN items i ON i.id = f.id;

\echo
\echo '=== CHECK 5: code next to punctuation, whitespace vs default tokenizer ==='
CREATE TEMP TABLE t5 (id int PRIMARY KEY, a text, b text);
INSERT INTO t5 VALUES (1, 'Invoice INV/24-25/0412, customer Sharma.', 'Invoice INV/24-25/0412, customer Sharma.');
CREATE INDEX t5_bm25 ON t5 USING bm25 (id, (a::pdb.whitespace), b);
\echo '--- whitespace field, query the code (comma sticks to the token)'
SELECT count(*) AS hits FROM t5 WHERE a ||| 'INV/24-25/0412';
\echo '--- default tokenizer field, query the code'
SELECT count(*) AS hits FROM t5 WHERE b ||| 'INV/24-25/0412';
\echo '--- default tokenizer field, query a different invoice with the same year part'
INSERT INTO t5 VALUES (2, 'Invoice INV/24-25/0999 customer Patel', 'Invoice INV/24-25/0999 customer Patel');
SELECT id FROM t5 WHERE b ||| 'INV/24-25/0412' ORDER BY id;
