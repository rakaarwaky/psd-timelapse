"""
Module: models.py

Tujuan:
    SQLAlchemy ORM models untuk database schema

Masalah:
    Butuh database models yang terstruktur untuk menyimpan user, project, render job, dan media

Solusi:
    Implementasi SQLAlchemy models dengan proper relationships dan indexes
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    Float,
    Enum as SQLEnum,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


if TYPE_CHECKING:
    pass


# ===============================
# User Model
# ===============================


class User(Base):
    """User model for authentication and authorization."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    role = Column(
        String(50), default="user", nullable=False, index=True
    )  # admin, editor, user
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    projects = relationship(
        "Project", back_populates="user", cascade="all, delete-orphan"
    )
    media_files = relationship(
        "Media", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', role='{self.role}')>"


# ===============================
# Project Model
# ===============================


class Project(Base):
    """Project model for storing PSD timelapse projects."""

    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    status = Column(
        String(50), default="active", nullable=False, index=True
    )  # active, archived, deleted
    settings = Column(Text, nullable=True)  # JSON string for project settings
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    user = relationship("User", back_populates="projects")
    render_jobs = relationship(
        "RenderJob", back_populates="project", cascade="all, delete-orphan"
    )
    media = relationship(
        "Media", back_populates="project", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Project(id={self.id}, name='{self.name}', status='{self.status}')>"


# ===============================
# Render Job Model
# ===============================


class RenderJob(Base):
    """Render job model for tracking PSD rendering tasks."""

    __tablename__ = "render_jobs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    status = Column(
        String(50), default="pending", nullable=False, index=True
    )  # pending, running, completed, failed, cancelled
    progress = Column(Float, default=0.0, nullable=False)  # 0-100
    config = Column(Text, nullable=False)  # JSON string for render config
    output_path = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    project = relationship("Project", back_populates="render_jobs")

    def __repr__(self) -> str:
        return f"<RenderJob(id={self.id}, status='{self.status}', progress={self.progress}%)>"


# ===============================
# Media Model
# ===============================


class Media(Base):
    """Media model for storing uploaded PSD files and other media."""

    __tablename__ = "media"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False, unique=True)
    file_size = Column(Integer, nullable=False)  # File size in bytes
    mime_type = Column(String(100), nullable=True)
    thumbnail_path = Column(String(500), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    user = relationship("User", back_populates="media_files")
    project = relationship("Project", back_populates="media")

    def __repr__(self) -> str:
        return f"<Media(id={self.id}, filename='{self.filename}', path='{self.file_path}')>"


# ===============================
# Refresh Token Model (for token blacklisting)
# ===============================


class RefreshToken(Base):
    """Refresh token model for token management."""

    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(500), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False, index=True)
    revoked_at = Column(DateTime, nullable=True)

    # Relationship
    user = relationship("User")

    def __repr__(self) -> str:
        return f"<RefreshToken(id={self.id}, user_id={self.user_id}, expires_at={self.expires_at})>"


__all__ = [
    "Base",
    "User",
    "Project",
    "RenderJob",
    "Media",
    "RefreshToken",
]
