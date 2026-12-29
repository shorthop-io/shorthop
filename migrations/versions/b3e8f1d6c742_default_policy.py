"""escalation_policies.is_default: which policy pages a team when nobody chose one

Expand-only: a column with a server default (an older replica still inserts without it) and a
partial unique index, so a team has at most one default.

Revision ID: b3e8f1d6c742
Revises: a7d4e2b9c615
Create Date: 2026-12-28
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b3e8f1d6c742"
down_revision: Union[str, None] = "a7d4e2b9c615"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("escalation_policies") as batch:
        batch.add_column(sa.Column("is_default", sa.Boolean(), nullable=False,
                                   server_default=sa.false()))
    op.create_index("uq_policy_team_default", "escalation_policies", ["team_id"], unique=True,
                    sqlite_where=sa.text("is_default"), postgresql_where=sa.text("is_default"))


def downgrade() -> None:
    op.drop_index("uq_policy_team_default", table_name="escalation_policies")
    with op.batch_alter_table("escalation_policies") as batch:
        batch.drop_column("is_default")
