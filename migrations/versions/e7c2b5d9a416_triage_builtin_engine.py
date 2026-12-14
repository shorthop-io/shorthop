"""built-in triage engine: mcp_servers, builtin profile fields, run costs (AI triage P4)

Revision ID: e7c2b5d9a416
Revises: d3a8f6c1e275
Create Date: 2026-11-01

Expand-only: one new table, nullable or server-defaulted columns.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'e7c2b5d9a416'
down_revision: Union[str, None] = 'd3a8f6c1e275'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        'mcp_servers',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('url', sa.String(length=500), nullable=False),
        sa.Column('auth_kind', sa.String(length=10), nullable=False, server_default='none'),
        sa.Column('auth_header_name', sa.String(length=100), nullable=True),
        sa.Column('auth_secret', sa.String(length=1000), nullable=True),
        sa.Column('tools_cache', JSONB, nullable=True),
        sa.Column('tools_cached_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_ok_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )
    with op.batch_alter_table('triage_profiles', schema=None) as b:
        b.add_column(sa.Column('provider', sa.String(length=30), nullable=True))
        b.add_column(sa.Column('model', sa.String(length=100), nullable=True))
        b.add_column(sa.Column('base_url', sa.String(length=500), nullable=True))
        b.add_column(sa.Column('api_key', sa.String(length=500), nullable=True))
        b.add_column(sa.Column('effort', sa.String(length=10), nullable=True))
        b.add_column(sa.Column('tool_allowlist', JSONB, nullable=True))
        b.add_column(sa.Column('instructions', sa.Text(), nullable=True))
        b.add_column(sa.Column('max_turns', sa.Integer(), nullable=False, server_default='8'))
        b.add_column(sa.Column('max_wall_s', sa.Integer(), nullable=False, server_default='180'))
        b.add_column(sa.Column('max_jobs_per_hour', sa.Integer(), nullable=False, server_default='30'))
        b.add_column(sa.Column('min_level', sa.String(length=20), nullable=True))
    with op.batch_alter_table('triage_jobs', schema=None) as b:
        b.add_column(sa.Column('model', sa.String(length=100), nullable=True))
        b.add_column(sa.Column('tokens_in', sa.Integer(), nullable=True))
        b.add_column(sa.Column('tokens_out', sa.Integer(), nullable=True))
        b.add_column(sa.Column('cost', sa.Float(), nullable=True))
        b.add_column(sa.Column('tool_calls', JSONB, nullable=True))
        b.add_column(sa.Column('cut_short', sa.Boolean(), nullable=False, server_default=sa.false()))
        b.add_column(sa.Column('requested_by', sa.String(length=254), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('triage_jobs', schema=None) as b:
        for c in ('requested_by', 'cut_short', 'tool_calls', 'cost', 'tokens_out', 'tokens_in', 'model'):
            b.drop_column(c)
    with op.batch_alter_table('triage_profiles', schema=None) as b:
        for c in ('min_level', 'max_jobs_per_hour', 'max_wall_s', 'max_turns', 'instructions',
                  'tool_allowlist', 'effort', 'api_key', 'base_url', 'model', 'provider'):
            b.drop_column(c)
    op.drop_table('mcp_servers')
