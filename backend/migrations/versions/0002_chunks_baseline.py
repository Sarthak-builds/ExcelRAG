"""chunks_baseline: the A0 ablation index (fixed-size chunks, no filters, eval only)

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE chunks_baseline (
            id bigserial PRIMARY KEY,
            source text NOT NULL,
            sheet text NOT NULL,
            row_start integer NOT NULL,
            row_end integer NOT NULL,
            text text NOT NULL,
            embedding vector(1024) NOT NULL
        );
        CREATE INDEX chunks_baseline_embedding_hnsw ON chunks_baseline
            USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE chunks_baseline;")
