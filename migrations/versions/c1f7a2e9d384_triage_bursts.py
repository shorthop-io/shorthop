"""triage bursts: per-profile windows + merge rules, merged job rows (AI triage P2, triage.md)

Revision ID: c1f7a2e9d384
Revises: b9e3d1a7c540
Create Date: 2026-11-01

Expand-only: nullable or server-defaulted columns; the previous release ignores them.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'c1f7a2e9d384'
down_revision: Union[str, None] = 'b9e3d1a7c540'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    with op.batch_alter_table('triage_profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('collection_window_s', sa.Integer(), nullable=False, server_default='60'))
        batch_op.add_column(sa.Column('max_window_s', sa.Integer(), nullable=False, server_default='180'))
        batch_op.add_column(sa.Column('merge_labels', JSONB, nullable=True))
        batch_op.add_column(sa.Column('related_threshold', sa.Float(), nullable=False, server_default='0.5'))
    with op.batch_alter_table('triage_jobs', schema=None) as batch_op:
        batch_op.add_column(sa.Column('merged_into_id', sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column('why', sa.Text(), nullable=True))
        batch_op.create_foreign_key('fk_triage_jobs_merged_into', 'triage_jobs',
                                    ['merged_into_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('triage_jobs', schema=None) as batch_op:
        batch_op.drop_constraint('fk_triage_jobs_merged_into', type_='foreignkey')
        batch_op.drop_column('why')
        batch_op.drop_column('merged_into_id')
    with op.batch_alter_table('triage_profiles', schema=None) as batch_op:
        batch_op.drop_column('related_threshold')
        batch_op.drop_column('merge_labels')
        batch_op.drop_column('max_window_s')
        batch_op.drop_column('collection_window_s')
