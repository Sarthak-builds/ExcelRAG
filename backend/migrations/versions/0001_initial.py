"""tenants, users, workbooks, chunks (HNSW + BM25 + GIN), ingest_jobs

Revision ID: 0001
Revises:
"""

from alembic import op

revision = "0001"
down_revision = None

_TABLES = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_search;

CREATE TABLE tenants (id text PRIMARY KEY, name text NOT NULL);

CREATE TABLE users (
    id text PRIMARY KEY,
    tenant_id text NOT NULL REFERENCES tenants(id),
    email text NOT NULL UNIQUE,
    groups text[] NOT NULL DEFAULT '{}'
);

CREATE TABLE workbooks (
    id uuid PRIMARY KEY,
    tenant_id text NOT NULL REFERENCES tenants(id),
    name text NOT NULL,
    file_sha256 varchar(64) NOT NULL,
    version integer NOT NULL,
    status text NOT NULL DEFAULT 'queued',
    effective_from date NOT NULL DEFAULT current_date,
    effective_to timestamptz,
    is_current boolean NOT NULL DEFAULT false,
    access_groups text[] NOT NULL DEFAULT '{}',
    uploaded_by text NOT NULL REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, name, version)
);
CREATE UNIQUE INDEX workbooks_one_current ON workbooks (tenant_id, name) WHERE is_current;

CREATE TABLE chunks (
    id text PRIMARY KEY,
    tenant_id text NOT NULL REFERENCES tenants(id),
    workbook_id uuid NOT NULL REFERENCES workbooks(id) ON DELETE CASCADE,
    workbook_name text NOT NULL,
    version integer NOT NULL,
    effective_from date NOT NULL,
    effective_to timestamptz,
    is_current boolean NOT NULL DEFAULT false,
    sheet text NOT NULL,
    table_id text NOT NULL,
    row_start integer NOT NULL,
    row_end integer NOT NULL,
    kind text NOT NULL DEFAULT 'rows',
    hidden boolean NOT NULL DEFAULT false,
    access_groups text[] NOT NULL,
    codes text NOT NULL DEFAULT '',
    lang text NOT NULL DEFAULT 'en',
    token_count integer NOT NULL,
    content_hash text NOT NULL,
    text text NOT NULL,
    embedding vector(1024) NOT NULL
);

CREATE TABLE ingest_jobs (
    id bigserial PRIMARY KEY,
    workbook_id uuid NOT NULL REFERENCES workbooks(id) ON DELETE CASCADE,
    state text NOT NULL DEFAULT 'queued',
    attempts integer NOT NULL DEFAULT 0,
    error text,
    locked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    payload jsonb NOT NULL DEFAULT '{}'
);
"""

_INDEXES = """
CREATE INDEX chunks_embedding_hnsw ON chunks
    USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);
CREATE INDEX chunks_bm25 ON chunks
    USING bm25 (id, (text::pdb.simple), (codes::pdb.whitespace)) WITH (key_field = 'id');
CREATE INDEX chunks_access_groups_gin ON chunks USING gin (access_groups);
CREATE INDEX chunks_tenant_current ON chunks (tenant_id, is_current);
CREATE INDEX chunks_content_hash ON chunks (workbook_id, content_hash);
"""


def upgrade() -> None:
    op.execute(_TABLES)
    op.execute(_INDEXES)


def downgrade() -> None:
    op.execute("DROP TABLE ingest_jobs, chunks, workbooks, users, tenants CASCADE;")
