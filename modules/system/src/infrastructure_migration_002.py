"""
Module: V002_create_system_audits.py

Tujuan:
    Penambahan tabel system_audits untuk tata kelola (Governance).

Masalah:
    Kebutuhan untuk mencatat event tingkat sistem dengan detail metadata JSONB yang lebih fleksibel.

Solusi:
    Script migrasi untuk membuat tabel system_audits dengan kolom event_id, actor, action, dan metadata.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_create_system_audits"
down_revision: Union[str, None] = "001_create_base_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "system_audits",
        sa.Column(
            "event_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor", sa.String(length=255), nullable=False),
        sa.Column("action", sa.String(length=255), nullable=False),
        sa.Column("resource", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        comment="System-level audit logs (Governance)",
    )
    
    op.create_index("idx_system_audits_timestamp", "system_audits", ["timestamp"])
    op.create_index("idx_system_audits_action", "system_audits", ["action"])
    op.create_index("idx_system_audits_actor", "system_audits", ["actor"])

    print("✅ Migration V2: system_audits table created")


def downgrade() -> None:
    op.drop_index("idx_system_audits_actor", table_name="system_audits")
    op.drop_index("idx_system_audits_action", table_name="system_audits")
    op.drop_index("idx_system_audits_timestamp", table_name="system_audits")
    op.drop_table("system_audits")
    print("✅ Migration V2: system_audits table dropped")
