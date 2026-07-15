"""
Purpose: Merged migrations concern — Alembic migration scripts 001 through 003.
"""

from __future__ import annotations


# ---- from infrastructure_migration_001.py ----


from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001_create_base_tables"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable UUID extension
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # Create users table
    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("tax_id", sa.String(length=50), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("phone_number", sa.String(length=20), nullable=True),
        sa.Column(
            "status", sa.String(length=20), server_default="ACTIVE", nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("tax_id"),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE', 'SUSPENDED')", name="ck_users_status"
        ),
        comment="User accounts table",
    )

    op.create_index("idx_users_email", "users", ["email"], unique=True)
    op.create_index("idx_users_tax_id", "users", ["tax_id"], unique=True)
    op.create_index("idx_users_status", "users", ["status"])
    op.create_index("idx_users_status_created", "users", ["status", "created_at"])

    # Create accounts table
    op.create_table(
        "accounts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "balance", sa.Numeric(15, 2), server_default=sa.text("0.00"), nullable=False
        ),
        sa.Column(
            "currency", sa.String(length=3), server_default="IDR", nullable=False
        ),
        sa.Column(
            "status", sa.String(length=20), server_default="ACTIVE", nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("balance >= 0", name="ck_accounts_balance_non_negative"),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE', 'SUSPENDED', 'CLOSED')",
            name="ck_accounts_status",
        ),
        sa.CheckConstraint(
            "currency IN ('IDR', 'USD', 'EUR', 'GBP', 'JPY', 'SGD')",
            name="ck_accounts_currency",
        ),
        comment="User financial accounts",
    )

    op.create_index("idx_accounts_user_id", "accounts", ["user_id"])

    # Create transaction_logs table
    op.create_table(
        "transaction_logs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("from_account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("to_account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column(
            "status", sa.String(length=20), server_default="PENDING", nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["from_account_id"], ["accounts.id"]),
        sa.ForeignKeyConstraint(["to_account_id"], ["accounts.id"]),
        sa.PrimaryKeyConstraint("id"),
        comment="Transaction audit log",
    )

    # Create audit_logs table
    op.create_table(
        "audit_logs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"]),
        sa.PrimaryKeyConstraint("id"),
        comment="System audit log",
    )

    print("✅ Migration V1: Base tables created (users, accounts, logs)")


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("transaction_logs")
    op.drop_table("accounts")
    op.drop_index("idx_users_status_created", table_name="users")
    op.drop_index("idx_users_status", table_name="users")
    op.drop_index("idx_users_tax_id", table_name="users")
    op.drop_index("idx_users_email", table_name="users")
    op.drop_table("users")
    op.execute('DROP EXTENSION IF EXISTS "uuid-ossp"')
    print("✅ Migration V1: All tables dropped (rollback)")


# ---- from infrastructure_migration_002.py ----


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


# ---- from infrastructure_migration_003.py ----


from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003_create_render_tables"
down_revision: Union[str, None] = "002_create_system_audits"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create projects table (PRD §6)
    op.create_table(
        "projects",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column(
            "status",
            sa.String(50),
            server_default="queued",
            nullable=False,
            comment="queued, started, finished, failed, deferred",
        ),
        sa.Column(
            "psd_file_uri",
            sa.String(1000),
            nullable=True,
            comment="URI MinIO/S3 File Input",
        ),
        sa.Column(
            "video_file_uri",
            sa.String(1000),
            nullable=True,
            comment="URI MinIO/S3 Hasil Output Final",
        ),
        sa.Column(
            "render_config",
            sa.JSON(),
            nullable=True,
            comment="Konfigurasi Serializer RenderConfigEntity",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        comment="Project render job submissions per PRD §6",
    )

    op.create_index("idx_projects_user_id", "projects", ["user_id"])
    op.create_index("idx_projects_status", "projects", ["status"])
    op.create_index("idx_projects_created_at", "projects", ["created_at"])

    # Create render_jobs table
    op.create_table(
        "render_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(50),
            server_default="QUEUED",
            nullable=False,
        ),
        sa.Column("output_path", sa.String(1000), nullable=True),
        sa.Column("error_message", sa.String(), nullable=True),
        sa.Column("progress", sa.Float(), server_default="0.0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        comment="Individual render job execution tracking",
    )

    op.create_index("idx_render_jobs_project_id", "render_jobs", ["project_id"])
    op.create_index("idx_render_jobs_status", "render_jobs", ["status"])

    print("✅ Migration V3: Projects and render_jobs tables created (PRD §6)")


def downgrade() -> None:
    op.drop_index("idx_render_jobs_status", table_name="render_jobs")
    op.drop_index("idx_render_jobs_project_id", table_name="render_jobs")
    op.drop_table("render_jobs")
    op.drop_index("idx_projects_created_at", table_name="projects")
    op.drop_index("idx_projects_status", table_name="projects")
    op.drop_index("idx_projects_user_id", table_name="projects")
    op.drop_table("projects")
    print("✅ Migration V3: Projects and render_jobs tables dropped (rollback)")
