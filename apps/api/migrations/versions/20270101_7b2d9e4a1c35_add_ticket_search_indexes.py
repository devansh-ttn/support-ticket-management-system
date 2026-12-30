"""add ticket search indexes

Revision ID: 7b2d9e4a1c35
Revises: 63ac32a1ebec
Create Date: 2027-01-01 09:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "7b2d9e4a1c35"
down_revision: str | None = "63ac32a1ebec"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # pg_trgm is a trusted extension (PG 13+), so the database owner may create it. The tickets
    # table is still small when this ships; on a large one, build the indexes CONCURRENTLY.
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.create_index(
        "ix_tickets_title_trgm",
        "tickets",
        ["title"],
        postgresql_using="gin",
        postgresql_ops={"title": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_tickets_description_trgm",
        "tickets",
        ["description"],
        postgresql_using="gin",
        postgresql_ops={"description": "gin_trgm_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_tickets_description_trgm", table_name="tickets")
    op.drop_index("ix_tickets_title_trgm", table_name="tickets")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
