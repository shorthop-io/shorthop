"""status_events, status_updates and the publish outbox on status_pages (M7 step 2)

Expand-only: new tables, and columns that are nullable or have a server default, so an older
replica keeps working.

Revision ID: e3b7d9c1f504
Revises: d8c2f6a4e917
Create Date: 2026-12-28
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e3b7d9c1f504"
down_revision: Union[str, None] = "d8c2f6a4e917"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TS = sa.DateTime(timezone=True)
PAGE_COLUMNS = ("slug", "published", "published_at", "revision", "sent_revision", "confirmed_at", "next_send_at",
                "send_attempts", "send_error", "public_url")


def _link(table: str, other: str, target: str) -> None:
    op.create_table(
        table,
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column(other, sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["status_events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint([other], [f"{target}.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("event_id", other),
    )
    op.create_index(f"ix_{table}_{other}", table, [other])


def upgrade() -> None:
    with op.batch_alter_table("status_pages") as batch:
        batch.add_column(sa.Column("slug", sa.String(length=40), nullable=True))
        batch.add_column(sa.Column("published", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("published_at", TS, nullable=True))
        batch.add_column(sa.Column("revision", sa.BigInteger(), nullable=False, server_default="0"))
        batch.add_column(sa.Column("sent_revision", sa.BigInteger(), nullable=False, server_default="0"))
        batch.add_column(sa.Column("confirmed_at", TS, nullable=True))
        batch.add_column(sa.Column("next_send_at", TS, nullable=True))
        batch.add_column(sa.Column("send_attempts", sa.Integer(), nullable=False, server_default="0"))
        batch.add_column(sa.Column("send_error", sa.String(length=500), nullable=True))
        batch.add_column(sa.Column("public_url", sa.String(length=300), nullable=True))
    op.create_table(
        "status_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("page_id", sa.String(length=36), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("impact", sa.String(length=20), nullable=False),
        sa.Column("state", sa.String(length=20), nullable=False),
        sa.Column("started_at", TS, nullable=False),
        sa.Column("ended_at", TS, nullable=True),
        sa.Column("created_by", sa.String(length=254), nullable=False),
        sa.ForeignKeyConstraint(["page_id"], ["status_pages.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_status_events_page_id", "status_events", ["page_id"])
    _link("status_event_components", "component_id", "status_components")
    _link("status_event_incidents", "incident_id", "incidents")
    op.create_table(
        "status_updates",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("at", TS, nullable=False),
        sa.Column("state", sa.String(length=20), nullable=False),
        sa.Column("impact", sa.String(length=20), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("author", sa.String(length=254), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["status_events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_status_updates_event_id", "status_updates", ["event_id"])


def downgrade() -> None:
    for table in ("status_updates", "status_event_incidents", "status_event_components", "status_events"):
        op.drop_table(table)
    with op.batch_alter_table("status_pages") as batch:
        for name in PAGE_COLUMNS:
            batch.drop_column(name)
