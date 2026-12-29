"""notifications: what became of a push after the relay took it

Expand-only: three nullable columns and one index. NULL receipt_status = nothing to ask the
relay about, the truth for every existing row.

Revision ID: e1a6c3f8b720
Revises: d2b7e9f4a618
Create Date: 2026-12-27
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e1a6c3f8b720"
down_revision: Union[str, None] = "d2b7e9f4a618"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.add_column(sa.Column("relay_delivery_id", sa.BigInteger(), nullable=True))
        batch.add_column(sa.Column("receipt_status", sa.String(10), nullable=True))
        batch.add_column(sa.Column("receipt_check_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_index("ix_notification_receipt_due", ["receipt_status", "receipt_check_at"])


def downgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.drop_index("ix_notification_receipt_due")
        for col in ("receipt_check_at", "receipt_status", "relay_delivery_id"):
            batch.drop_column(col)
