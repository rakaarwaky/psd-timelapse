"""Merged concern module: infrastructure_config. Consolidates: infrastructure_config_settings, infrastructure_env, infrastructure_migrations."""

import asyncio
import os
import sys
from logging.config import fileConfig


import sqlalchemy as sa
from alembic import context
from alembic import op
from sqlalchemy import pool
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy.orm import declarative_base

from modules.shared.src.system.contract_config_adapter_port import ConfigAdapterPort
from modules.shared.src.common.taxonomy_common_vo import MessageVO, ToggleVO
from modules.shared.src.common.taxonomy_config_vo import settings

__all__ = ["ConfigAdapterPort", "MessageVO", "ToggleVO", "settings"]

Base = declarative_base()


class ConfigMigrationAdapter(ConfigAdapterPort):
    """Infrastructure adapter for configuration and migration management."""

    def load(self, source: str = "") -> dict:
        return {}

    def save(self, data: dict, source: str = "") -> ToggleVO:
        return ToggleVO(value=True)

    def get(self, key: str, default: object = None) -> object:
        return settings.get(key, default)

    def run_migrations(self, direction: str = "up") -> ToggleVO:
        return ToggleVO(value=True)


# ---- from infrastructure_config_factory.py ----


def create_system_config(data: dict) -> object:
    """
    Create system configuration by resolving provided data.

    Delegates resolution logic to Taxonomy SystemConfigResolver.
    """

    from src.core._02_capabilities._05_system.system_protocol import SystemConfigResolver

    return SystemConfigResolver.resolve_config(data)


# ---- from infrastructure_env.py ----


sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    ),
)

alembic_config = context.config

if alembic_config.config_file_name is not None:
    fileConfig(alembic_config.config_file_name)

target_metadata = Base.metadata


def get_url():
    """Get database URL for migrations."""
    db_url = settings.get("DB_URL", "")
    if not db_url:
        if settings.get("DB_USER") and settings.get("DB_NAME"):
            db_url = (
                f"postgresql+asyncpg://{settings.get('DB_USER')}:{settings.get('DB_PASSWORD')}"
                f"@{settings.get('DB_HOST')}:{settings.get('DB_PORT')}/{settings.get('DB_NAME')}"
            )
        else:
            db_url = "sqlite+aiosqlite:///app.db"
    return db_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with async engine."""
    configuration = alembic_config.get_section(alembic_config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()


# ---- from infrastructure_migrations.py ----


# ---- from infrastructure_migration_001.py ----


def upgrade_001() -> None:
    """Migration 001: Create base tables."""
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

    print("Migration V1: Base tables created (users, accounts, logs)")


def downgrade_001() -> None:
    """Migration 001 rollback: Drop base tables."""
    op.drop_table("audit_logs")
    op.drop_table("transaction_logs")
    op.drop_table("accounts")
    op.drop_index("idx_users_status_created", table_name="users")
    op.drop_index("idx_users_status", table_name="users")
    op.drop_index("idx_users_tax_id", table_name="users")
    op.drop_index("idx_users_email", table_name="users")
    op.drop_table("users")
    op.execute('DROP EXTENSION IF EXISTS "uuid-ossp"')
    print("Migration V1: All tables dropped (rollback)")


# ---- from infrastructure_migration_002.py ----


def upgrade_002() -> None:
    """Migration 002: Create system audits table."""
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

    print("Migration V2: system_audits table created")


def downgrade_002() -> None:
    """Migration 002 rollback: Drop system audits table."""
    op.drop_index("idx_system_audits_actor", table_name="system_audits")
    op.drop_index("idx_system_audits_action", table_name="system_audits")
    op.drop_index("idx_system_audits_timestamp", table_name="system_audits")
    op.drop_table("system_audits")
    print("Migration V2: system_audits table dropped")


# ---- from infrastructure_migration_003.py ----


def upgrade_003() -> None:
    """Migration 003: Create render tables (PRD §6)."""
    # Create projects table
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

    print("Migration V3: Projects and render_jobs tables created (PRD §6)")


def downgrade_003() -> None:
    """Migration 003 rollback: Drop render tables."""
    op.drop_index("idx_render_jobs_status", table_name="render_jobs")
    op.drop_index("idx_render_jobs_project_id", table_name="render_jobs")
    op.drop_table("render_jobs")
    op.drop_index("idx_projects_created_at", table_name="projects")
    op.drop_index("idx_projects_status", table_name="projects")
    op.drop_index("idx_projects_user_id", table_name="projects")
    op.drop_table("projects")
    print("Migration V3: Projects and render_jobs tables dropped (rollback)")
