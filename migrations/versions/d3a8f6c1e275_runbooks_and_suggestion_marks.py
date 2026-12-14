"""runbooks + runbook_versions + suggestion_marks (AI triage P3, triage.md)

Revision ID: d3a8f6c1e275
Revises: c1f7a2e9d384
Create Date: 2026-11-01

Three new tables, expand-only: the previous release runs against it unchanged.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'd3a8f6c1e275'
down_revision: Union[str, None] = 'c1f7a2e9d384'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'runbooks',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('signature', sa.String(length=64), nullable=False),
        sa.Column('alertname', sa.String(length=200), nullable=False, server_default=''),
        sa.Column('team_id', sa.String(length=36), nullable=True),
        sa.Column('title', sa.String(length=200), nullable=False, server_default=''),
        sa.Column('body', sa.Text(), nullable=False, server_default=''),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('source_event_id', sa.Integer(), nullable=True),
        sa.Column('updated_by', sa.String(length=254), nullable=False, server_default=''),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['team_id'], ['teams.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('signature'),
    )
    op.create_table(
        'runbook_versions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('runbook_id', sa.String(length=36), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False, server_default=''),
        sa.Column('body', sa.Text(), nullable=False, server_default=''),
        sa.Column('edited_by', sa.String(length=254), nullable=False, server_default=''),
        sa.Column('edited_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['runbook_id'], ['runbooks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('runbook_id', 'version', name='uq_runbook_version'),
    )
    with op.batch_alter_table('runbook_versions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_runbook_versions_runbook_id'), ['runbook_id'], unique=False)
    op.create_table(
        'suggestion_marks',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('event_id', sa.Integer(), nullable=False),
        sa.Column('user_email', sa.String(length=254), nullable=False),
        sa.Column('verdict', sa.String(length=10), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['timeline_events.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('event_id', 'user_email', name='uq_suggestion_mark'),
    )
    with op.batch_alter_table('suggestion_marks', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_suggestion_marks_event_id'), ['event_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('suggestion_marks', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_suggestion_marks_event_id'))
    op.drop_table('suggestion_marks')
    with op.batch_alter_table('runbook_versions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_runbook_versions_runbook_id'))
    op.drop_table('runbook_versions')
    op.drop_table('runbooks')
