"""devices: how the phone wants this Shorthop's pages (one app, several Shorthops)

Expand-only: three nullable strings, sent by the app with its push token. NULL = as before
(no title label, the "alerts" channel, no interruption level).

Revision ID: b7e4c2a9d051
Revises: f4a9c3e1b852
Create Date: 2026-11-29
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7e4c2a9d051"
down_revision: Union[str, None] = "f4a9c3e1b852"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("devices") as batch:
        batch.add_column(sa.Column("push_label", sa.String(length=40), nullable=True))
        batch.add_column(sa.Column("push_channel", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("push_interruption", sa.String(length=20), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("devices") as batch:
        batch.drop_column("push_interruption")
        batch.drop_column("push_channel")
        batch.drop_column("push_label")
