"""workbook_tables: one row per Parquet snapshot, for the SQL tool

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE workbook_tables (
            id uuid PRIMARY KEY,
            tenant_id text NOT NULL REFERENCES tenants(id),
            workbook_id uuid NOT NULL REFERENCES workbooks(id) ON DELETE CASCADE,
            workbook_name text NOT NULL,
            version integer NOT NULL,
            view_name text NOT NULL,
            sheet text NOT NULL,
            table_id text NOT NULL,
            parquet_path text NOT NULL,
            n_rows integer NOT NULL,
            columns jsonb NOT NULL,
            access_groups text[] NOT NULL,
            is_current boolean NOT NULL DEFAULT false,
            UNIQUE (workbook_id, view_name)
        );
        CREATE INDEX workbook_tables_tenant_current ON workbook_tables (tenant_id, is_current);
        CREATE INDEX workbook_tables_access_groups_gin ON workbook_tables USING gin (access_groups);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE workbook_tables;")
