"""status_pages, status_components, status_sources: the internal status view (M7 step 1)

Expand-only: three new tables an older replica does not know about.

Revision ID: c5f1a8e3b926
Revises: b3e8f1d6c742
Create Date: 2026-12-28
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c5f1a8e3b926"
down_revision: Union[str, None] = "b3e8f1d6c742"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "status_pages",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("created_at", TS, nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "status_components",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("page_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("group_name", sa.String(length=120), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("created_at", TS, nullable=False),
        sa.Column("observed", sa.String(length=20), nullable=False),
        sa.Column("observed_since", TS, nullable=True),
        sa.Column("observed_at", TS, nullable=True),
        sa.Column("observed_why", JSONB, nullable=False),
        sa.ForeignKeyConstraint(["page_id"], ["status_pages.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_status_components_page_id", "status_components", ["page_id"])
    op.create_table(
        "status_sources",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("component_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("impact", sa.String(length=20), nullable=False),
        sa.Column("matchers", JSONB, nullable=False),
        sa.Column("watch_check_id", sa.String(length=36), nullable=True),
        sa.Column("watch_seen", JSONB, nullable=True),
        sa.Column("watch_seen_at", TS, nullable=True),
        sa.ForeignKeyConstraint(["component_id"], ["status_components.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_status_sources_component_id", "status_sources", ["component_id"])


def downgrade() -> None:
    op.drop_table("status_sources")
    op.drop_table("status_components")
    op.drop_table("status_pages")
