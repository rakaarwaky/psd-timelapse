"""
Module: V003_create_render_tables.py

Tujuan:
    Migrasi database untuk membuat tabel render.

Masalah:
    Database membutuhkan struktur tabel yang tepat untuk menyimpan data proyek dan job render (PRD §6).

Solusi:
    Script migrasi SQL/Alembic untuk inisialisasi tabel projects dan render_jobs.
"""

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
