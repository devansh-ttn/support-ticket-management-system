"""add session rotation columns

Revision ID: a3f1c5d2b7e9
Revises: 1ce6f873434d
Create Date: 2026-12-30 10:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a3f1c5d2b7e9"
down_revision: str | None = "1ce6f873434d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # All nullable: a plain metadata change, no table rewrite or long lock.
    op.add_column("sessions", sa.Column("user_agent", sa.String(length=512), nullable=True))
    op.add_column("sessions", sa.Column("ip", sa.String(length=45), nullable=True))
    op.add_column("sessions", sa.Column("rotated_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("sessions", "rotated_at")
    op.drop_column("sessions", "ip")
    op.drop_column("sessions", "user_agent")
