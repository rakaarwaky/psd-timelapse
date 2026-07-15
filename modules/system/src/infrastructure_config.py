"""Merged concern module: infrastructure_config. Consolidates: infrastructure_config_settings, infrastructure_env, infrastructure_migrations."""

from __future__ import annotations


# ---- from infrastructure_config_settings.py ----


import logging
import os
from typing import Any, Dict, Literal, Optional

from pydantic import ConfigDict, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings

from modules.shared.src.scripting.taxonomy_scripting_constant import DEFAULT_FPS

logger = logging.getLogger(__name__)


class PlatformConfig(BaseSettings):
    """
    Schema validasi konfigurasi menggunakan Pydantic.
    """

    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

    # Environment
    NODE_ENV: Literal["development", "test", "production"] = "development"
    LOG_LEVEL: Literal["ERROR", "WARN", "INFO", "DEBUG"] = "INFO"
    PORT: int = 3000

    # Security
    API_KEY: SecretStr = Field(..., min_length=1)
    JWT_SECRET: SecretStr = Field(..., min_length=32)

    # Telemetry
    OTLP_ENDPOINT: str = "http://localhost:4318/v1/traces"
    SERVICE_NAME: str = "psd-timelapse"
    SERVICE_VERSION: str = "1.0.0"

    # Database
    DB_HOST: str = Field(..., min_length=1)
    DB_PORT: int = Field(..., gt=0, lt=65536)
    DB_USER: str = Field(..., min_length=1)
    DB_PASSWORD: SecretStr = Field(..., min_length=1)
    DB_NAME: str = "psd_timelapse_db"

    # Database Pool
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600

    # Storage (MinIO/S3)
    STORAGE_DRIVER: Literal["local", "s3", "minio"] = "minio"
    STORAGE_LOCAL_ROOT: str = "./media/storage"
    S3_ENDPOINT: Optional[str] = None
    S3_ACCESS_KEY: Optional[str] = None
    S3_SECRET_KEY: Optional[SecretStr] = None
    S3_BUCKET_NAME: str = "psd-timelapse"
    S3_USE_MINIO: bool = True

    # Encryption
    ENCRYPTION_KEY: SecretStr = Field(..., min_length=32)

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[SecretStr] = None

    # Scheduler
    SCHEDULER_JOBS: Dict[str, Any] = {}

    # Messaging
    MESSAGING_PUBSUB_HISTORY: int = 1000

    # Webhooks
    WEBHOOK_TIMEOUT: int = 30

    # Resilience (Rate Limit & Circuit Breaker)
    EMAIL_RATE_LIMIT: int = 10
    API_RATE_LIMIT: int = 100
    CIRCUIT_FAILURE_THRESHOLD: int = 5
    CIRCUIT_RECOVERY_TIMEOUT: int = 300

    # Video Rendering
    VIDEO_DEFAULT_FPS: int = int(DEFAULT_FPS)
    VIDEO_DEFAULT_CODEC: str = "mpeg4"
    VIDEO_DEFAULT_FORMAT: str = "mp4"

    @field_validator("DB_PORT", mode="before")
    @classmethod
    def parse_port(cls, v):
        if isinstance(v, str):
            return int(v)
        return v


class ConfigLoader:
    """
    A singleton-like class to load and provide configuration settings.
    This class wraps the Pydantic PlatformConfig to allow for easier access
    and potential runtime modification/mocking in testing.
    """

    _instance: Optional["ConfigLoader"] = None
    _settings: Optional[PlatformConfig] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_settings()
        return cls._instance

    def _load_settings(self):
        _env_file = ".env" if os.path.exists(".env") else None
        try:
            self._settings = PlatformConfig(_env_file=_env_file)
        except Exception as e:
            logger.warning(
                f"Failed to load strict PlatformConfig from .env: {e}. Falling back to test mock."
            )
            # Fallback for testing environments
            self._settings = PlatformConfig(
                _env_file=None,
                API_KEY="mock",
                JWT_SECRET="mock_secret_long_enough_for_32_chars_123",
                DB_HOST="mock",
                DB_PORT=5432,
                DB_USER="mock",
                DB_PASSWORD="mock_password",
                ENCRYPTION_KEY="mock_encryption_key_long_enough_123",
                S3_ENDPOINT="http://localhost:9000",
                S3_ACCESS_KEY="minioadmin",
                S3_SECRET_KEY="minioadmin",
                S3_BUCKET_NAME="psd-timelapse-media",
            )

    @property
    def LOG_LEVEL(self) -> str:
        return self._settings.LOG_LEVEL

    @property
    def STORAGE_DRIVER(self) -> str:
        return self._settings.STORAGE_DRIVER

    @property
    def S3_ENDPOINT(self) -> Optional[str]:
        return self._settings.S3_ENDPOINT

    @property
    def S3_ACCESS_KEY(self) -> Optional[str]:
        return self._settings.S3_ACCESS_KEY

    @property
    def S3_SECRET_KEY(self) -> Optional[SecretStr]:
        return self._settings.S3_SECRET_KEY

    @property
    def S3_BUCKET_NAME(self) -> str:
        return self._settings.S3_BUCKET_NAME

    # Add other properties as needed, mirroring PlatformConfig

    def __getattr__(self, name: str) -> Any:
        """
        Delegate attribute access to the underlying PlatformConfig instance.
        This allows accessing any PlatformConfig attribute directly from ConfigLoader.
        """
        if self._settings is not None:
            return getattr(self._settings, name)
        raise AttributeError(
            f"'{self.__class__.__name__}' object has no attribute '{name}'"
        )


settings = ConfigLoader()

# `config` alias expected by infrastructure_queue (historical naming)
config = ConfigLoader()


# ---- from infrastructure_config_factory.py ----


from typing import Any, Dict


def create_system_config(data: Dict[str, Any]) -> Any:
    """
    Create system configuration by resolving provided data.

    Delegates resolution logic to Taxonomy SystemConfigResolver.
    """

    from src.core._02_capabilities._05_system.system_protocol import SystemConfigResolver  # UNRESOLVED

    return SystemConfigResolver.resolve_config(data)


# ---- from infrastructure_env.py ----


import asyncio
import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    ),
)

from modules.api.src.taxonomy_api_models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url():
    """Get database URL for migrations."""
    db_url = app_config.get("DB_URL", "")
    if not db_url:
        if app_config.get("DB_USER") and app_config.get("DB_NAME"):
            db_url = (
                f"postgresql+asyncpg://{app_config.get('DB_USER')}:{app_config.get('DB_PASSWORD')}"
                f"@{app_config.get('DB_HOST')}:{app_config.get('DB_PORT')}/{app_config.get('DB_NAME')}"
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
    configuration = config.get_section(config.config_ini_section)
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
