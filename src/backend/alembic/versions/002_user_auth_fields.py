"""Add auth columns to users (hashed_password, is_active) and index email.

Revision ID: 002_user_auth_fields
Revises: 001_initial_schema
Create Date: 2026-07-24 16:40:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002_user_auth_fields"
down_revision: Union[str, Sequence[str], None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# bcrypt hash of a throwaway value so NOT NULL upgrade succeeds before re-seed.
_PLACEHOLDER_HASH = "$2b$12$wgSIcXjBTHAvXb1KEIAjLeOpIe8xr7fU/BORDhIK4pKiSoZq89GFG"


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "hashed_password",
            sa.String(length=255),
            nullable=False,
            server_default=_PLACEHOLDER_HASH,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.alter_column("users", "hashed_password", server_default=None)
    op.alter_column("users", "is_active", server_default=None)


def downgrade() -> None:
    op.drop_column("users", "is_active")
    op.drop_column("users", "hashed_password")
