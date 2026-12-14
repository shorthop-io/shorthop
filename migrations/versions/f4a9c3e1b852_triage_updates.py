"""triage updates: update_of_id + the note a built-in run wrote (AI triage P5)

Revision ID: f4a9c3e1b852
Revises: e7c2b5d9a416
Create Date: 2026-11-01

Expand-only: two nullable columns.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'f4a9c3e1b852'
down_revision: Union[str, None] = 'e7c2b5d9a416'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('triage_jobs', schema=None) as b:
        b.add_column(sa.Column('update_of_id', sa.String(length=36), nullable=True))
        b.add_column(sa.Column('note', sa.Text(), nullable=True))
        b.create_foreign_key('fk_triage_jobs_update_of', 'triage_jobs', ['update_of_id'], ['id'],
                             ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('triage_jobs', schema=None) as b:
        b.drop_constraint('fk_triage_jobs_update_of', type_='foreignkey')
        b.drop_column('note')
        b.drop_column('update_of_id')
