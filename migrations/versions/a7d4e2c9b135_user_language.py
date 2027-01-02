"""users.language: what a person reads Shorthop in (M8 step 1)

Expand-only: nullable, so an older replica keeps working. NULL = the device's language.

Revision ID: a7d4e2c9b135
Revises: e3b7d9c1f504
Create Date: 2026-12-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7d4e2c9b135"
down_revision: Union[str, None] = "e3b7d9c1f504"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("language", sa.String(length=8), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_column("language")
