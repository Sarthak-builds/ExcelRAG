"""tenants.created_at: guest tenants expire by age (ADR-0012)

Revision ID: 0005
Revises: 0004
"""

from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.execute("ALTER TABLE tenants ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();")


def downgrade() -> None:
    op.execute("ALTER TABLE tenants DROP COLUMN created_at;")
