"""triage_profiles + triage_jobs + routes.triage_profile_id (AI triage P1, triage.md)

Revision ID: b9e3d1a7c540
Revises: a7c4e2f9b310
Create Date: 2026-11-01

Two new tables and one nullable column, expand-only: the previous release runs against it
unchanged (it neither reads nor writes them).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'b9e3d1a7c540'
down_revision: Union[str, None] = 'a7c4e2f9b310'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        'triage_profiles',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('mode', sa.String(length=20), nullable=False, server_default='webhook'),
        sa.Column('channel_id', sa.String(length=36), nullable=True),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['channel_id'], ['channels.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )
    op.create_table(
        'triage_jobs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('incident_id', sa.String(length=36), nullable=False),
        sa.Column('profile_id', sa.String(length=36), nullable=True),
        sa.Column('profile_name', sa.String(length=200), nullable=False, server_default=''),
        sa.Column('incident_ids', JSONB, nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pending'),
        sa.Column('not_before', sa.DateTime(timezone=True), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['incident_id'], ['incidents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['profile_id'], ['triage_profiles.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('triage_jobs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_triage_jobs_incident_id'), ['incident_id'], unique=False)
        batch_op.create_index('ix_triage_job_due', ['status', 'not_before'], unique=False)
    with op.batch_alter_table('routes', schema=None) as batch_op:
        batch_op.add_column(sa.Column('triage_profile_id', sa.String(length=36), nullable=True))
        batch_op.create_foreign_key('fk_routes_triage_profile', 'triage_profiles',
                                    ['triage_profile_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('routes', schema=None) as batch_op:
        batch_op.drop_constraint('fk_routes_triage_profile', type_='foreignkey')
        batch_op.drop_column('triage_profile_id')
    with op.batch_alter_table('triage_jobs', schema=None) as batch_op:
        batch_op.drop_index('ix_triage_job_due')
        batch_op.drop_index(batch_op.f('ix_triage_jobs_incident_id'))
    op.drop_table('triage_jobs')
    op.drop_table('triage_profiles')
