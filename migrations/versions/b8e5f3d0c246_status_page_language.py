"""status_pages.language: what a public status page is in (M8 step 6)

Expand-only: pages that exist stay English, and an older replica keeps working.

Revision ID: b8e5f3d0c246
Revises: a7d4e2c9b135
Create Date: 2026-12-31
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b8e5f3d0c246"
down_revision: Union[str, None] = "a7d4e2c9b135"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("status_pages") as batch:
        batch.add_column(sa.Column("language", sa.String(length=8), nullable=False, server_default="en"))


def downgrade() -> None:
    with op.batch_alter_table("status_pages") as batch:
        batch.drop_column("language")
