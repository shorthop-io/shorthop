"""phone_providers: several named accounts that text and call, tried in order

Expand-only: a new table and a nullable column. The one provider set up in Settings
(`phone_*` rows) becomes the first named one. ⚠️ Those rows stay: a replica still on the older
version reads them during the rollout. Nothing reads them after it.

Revision ID: d8c2f6a4e917
Revises: c5f1a8e3b926
Create Date: 2026-12-28
"""
import datetime as dt
import os
import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d8c2f6a4e917"
down_revision: Union[str, None] = "c5f1a8e3b926"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
KEYS = ("provider", "user", "secret", "account", "sms_from", "voice_from", "sound_url", "send_content")


def upgrade() -> None:
    providers = op.create_table(
        "phone_providers",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("config", JSON, nullable=False),
        sa.Column("secrets", JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    with op.batch_alter_table("notifications") as batch:
        batch.add_column(sa.Column("via", sa.Text(), nullable=True))

    settings = sa.table("settings", sa.column("key", sa.String), sa.column("value", JSON))
    rows = dict(op.get_bind().execute(sa.select(settings.c.key, settings.c.value).where(
        settings.c.key.in_([f"phone_{k}" for k in KEYS]))).all())
    if not rows:
        return      # nothing set in the UI: the environment, if anything, goes on applying
    # Each value as it was in force: the setting, else its environment variable.
    v = {k: rows.get(f"phone_{k}", os.getenv(f"PHONE_{k.upper()}", "")) for k in KEYS}
    kind = str(v["provider"] or "").strip().lower()
    if kind not in ("46elks", "twilio"):
        return
    config = {k: v[k] for k in ("user", "account", "sms_from", "voice_from", "sound_url") if v[k]}
    config.pop("sound_url" if kind == "twilio" else "account", None)
    config["send_content"] = str(v["send_content"]).lower() != "false"
    op.bulk_insert(providers, [{
        "id": str(uuid.uuid4()), "name": {"46elks": "46elks", "twilio": "Twilio"}[kind], "kind": kind, "position": 10,
        "enabled": True, "config": config, "secrets": {"secret": v["secret"]} if v["secret"] else {},
        "created_at": dt.datetime.now(dt.timezone.utc)}])


def downgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.drop_column("via")
    op.drop_table("phone_providers")
