"""messages: a send gateway for non-alert messages (M6 step 1)

Revision ID: c8f2d4a6e913
Revises: b7e4c2a9d051
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "c8f2d4a6e913"
down_revision: Union[str, None] = "b7e4c2a9d051"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


JSON = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    with op.batch_alter_table("integrations", schema=None) as batch_op:
        batch_op.add_column(sa.Column("allowed_channels", JSON, nullable=True))

    op.create_table(
        "messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("integration_id", sa.String(36),
                  sa.ForeignKey("integrations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("sender", sa.String(200), nullable=False),
        sa.Column("subject", sa.String(250), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("html", sa.Text(), nullable=True),
        sa.Column("blocks", JSON, nullable=True),
        sa.Column("idempotency_key", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("integration_id", "idempotency_key", name="uq_message_idempotency"),
    )
    op.create_index("ix_messages_integration_id", "messages", ["integration_id"])
    op.create_index("ix_messages_created_at", "messages", ["created_at"])

    op.create_table(
        "message_deliveries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("message_id", sa.String(36),
                  sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel_id", sa.String(36),
                  sa.ForeignKey("channels.id", ondelete="SET NULL"), nullable=True),
        sa.Column("channel_name", sa.String(200), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("destination", sa.String(500), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_message_deliveries_message_id", "message_deliveries", ["message_id"])
    op.create_index("ix_message_delivery_pending", "message_deliveries", ["status", "next_attempt_at"])


def downgrade() -> None:
    op.drop_table("message_deliveries")
    op.drop_table("messages")
    with op.batch_alter_table("integrations", schema=None) as batch_op:
        batch_op.drop_column("allowed_channels")
