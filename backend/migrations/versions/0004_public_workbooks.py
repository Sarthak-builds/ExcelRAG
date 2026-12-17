"""is_public on workbooks, chunks and workbook_tables (ADR-0012: shared sample workbooks)

Revision ID: 0004
Revises: 0003
"""

from alembic import op

revision = "0004"
down_revision = "0003"

TABLES = ("workbooks", "chunks", "workbook_tables")


def upgrade() -> None:
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ADD COLUMN is_public boolean NOT NULL DEFAULT false;")  # noqa: S608


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} DROP COLUMN is_public;")
