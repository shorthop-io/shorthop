"""notifications / devices: the phone confirmed the page

Expand-only: nullable columns. NULL = not known.

Revision ID: a7d4e2b9c615
Revises: e1a6c3f8b720
Create Date: 2026-12-27
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7d4e2b9c615"
down_revision: Union[str, None] = "e1a6c3f8b720"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.add_column(sa.Column("received_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("unconfirmed_at", sa.DateTime(timezone=True), nullable=True))
    with op.batch_alter_table("devices") as batch:
        batch.add_column(sa.Column("confirms", sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("devices") as batch:
        batch.drop_column("confirms")
    with op.batch_alter_table("notifications") as batch:
        batch.drop_column("unconfirmed_at")
        batch.drop_column("received_at")
