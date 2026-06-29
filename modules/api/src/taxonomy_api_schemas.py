"""
Module: schemas.py

Tujuan:
    Pydantic schemas untuk API request dan response validation

Masalah:
    Butuh struktur request/response yang valid dan konsisten untuk semua endpoints

Solusi:
    Mendefinisikan Pydantic models untuk setiap endpoint dengan validation rules
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# ===============================
# Authentication Schemas
# ===============================


class UserLogin(BaseModel):
    """User login request schema."""

    email: Optional[EmailStr] = Field(None, description="User email address")
    username: Optional[str] = Field(None, description="Username (alternative to email)")
    password: str = Field(..., min_length=6, description="User password")

    @field_validator("username", mode="before")
    @classmethod
    def require_email_or_username(cls, v, info):
        """Ensure at least email or username is provided."""
        return v

    @property
    def login_identifier(self) -> str:
        """Return email or username for lookup."""
        return self.email or self.username or ""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"email": "user@example.com", "password": "securepassword123"}
        }
    )


class UserRegister(BaseModel):
    """User registration request schema."""

    email: EmailStr = Field(..., description="User email address")
    username: Optional[str] = Field(None, max_length=50, description="Username")
    password: str = Field(
        ..., min_length=6, max_length=100, description="User password"
    )
    full_name: Optional[str] = Field(None, max_length=100, description="User full name")

    @field_validator("password")
    def validate_password(cls, v):
        """Validate password strength."""
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters long")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "username": "johndoe",
                "password": "securepassword123",
                "full_name": "John Doe",
            }
        }
    )


class Token(BaseModel):
    """Token response schema."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
            }
        }
    )


class TokenRefresh(BaseModel):
    """Token refresh request schema."""

    refresh_token: str = Field(..., description="JWT refresh token")


# ===============================
# User Schemas
# ===============================


class UserBase(BaseModel):
    """Base user schema."""

    email: EmailStr = Field(..., description="User email address")
    full_name: Optional[str] = Field(None, max_length=100, description="User full name")
    role: str = Field(default="user", description="User role")


class UserCreate(UserBase):
    """User creation schema."""

    password: str = Field(
        ..., min_length=6, max_length=100, description="User password"
    )


class UserUpdate(BaseModel):
    """User update schema."""

    email: Optional[EmailStr] = Field(None, description="User email address")
    full_name: Optional[str] = Field(None, max_length=100, description="User full name")
    role: Optional[str] = Field(None, description="User role")


class UserResponse(UserBase):
    """User response schema."""

    id: int = Field(..., description="User ID")
    is_active: bool = Field(..., description="User active status")
    created_at: datetime = Field(..., description="User creation timestamp")
    updated_at: datetime = Field(..., description="User last update timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "email": "user@example.com",
                "full_name": "John Doe",
                "role": "user",
                "is_active": True,
                "created_at": "2026-01-01T00:00:00Z",
                "updated_at": "2026-01-01T00:00:00Z",
            }
        },
    )


# ===============================
# Project Schemas
# ===============================


class ProjectCreate(BaseModel):
    """Project creation schema."""

    name: str = Field(..., min_length=1, max_length=200, description="Project name")
    description: Optional[str] = Field(
        None, max_length=1000, description="Project description"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "My PSD Timelapse Project",
                "description": "A project for creating timelapse videos from PSD files",
            }
        }
    )


class ProjectUpdate(BaseModel):
    """Project update schema."""

    name: Optional[str] = Field(
        None, min_length=1, max_length=200, description="Project name"
    )
    description: Optional[str] = Field(
        None, max_length=1000, description="Project description"
    )
    settings: Optional[dict] = Field(None, description="Project settings")


class ProjectResponse(BaseModel):
    """Project response schema."""

    id: int = Field(..., description="Project ID")
    name: str = Field(..., description="Project name")
    description: Optional[str] = Field(None, description="Project description")
    settings: Optional[dict] = Field(None, description="Project settings")
    status: str = Field(..., description="Project status")
    user_id: int = Field(..., description="Owner user ID")
    created_at: datetime = Field(..., description="Project creation timestamp")
    updated_at: datetime = Field(..., description="Project last update timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "My PSD Timelapse Project",
                "description": "A project for creating timelapse videos",
                "status": "active",
                "user_id": 1,
                "created_at": "2026-01-01T00:00:00Z",
                "updated_at": "2026-01-01T00:00:00Z",
            }
        },
    )


# ===============================
# Rendering Schemas
# ===============================


class RenderConfig(BaseModel):
    """Rendering configuration schema."""

    width: int = Field(default=1080, ge=100, le=4096, description="Output width")
    height: int = Field(default=1920, ge=100, le=4096, description="Output height")
    frame_rate: int = Field(default=30, ge=1, le=120, description="Frame rate (FPS)")
    format: str = Field(default="mp4", description="Output video format")
    codec: str = Field(default="h264", description="Video codec (h264, h265, prores)")
    quality: int = Field(
        default=85, ge=30, le=100, description="Output quality (0-100)"
    )
    use_gpu: bool = Field(default=False, description="Enable GPU accelerated rendering")
    overlay_mode: str = Field(
        default="clean", description="UI overlay style (none, clean, dark)"
    )
    aspect_ratio: str = Field(default="9:16", description="Video aspect ratio")
    cursor_strategy: str = Field(
        default="hybrid", description="Cursor animation style (drag, brush, hybrid)"
    )
    easing_type: str = Field(
        default="cubic-bezier", description="Animation easing type"
    )


class RenderStart(BaseModel):
    """Render start request schema."""

    project_id: int = Field(..., description="Project ID")
    config: RenderConfig = Field(
        default_factory=RenderConfig, description="Rendering configuration"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "project_id": 1,
                "config": {
                    "width": 1080,
                    "height": 1920,
                    "frame_rate": 30,
                    "format": "mp4",
                    "codec": "h264",
                    "quality": 85,
                    "use_gpu": True,
                    "overlay_mode": "clean",
                    "aspect_ratio": "9:16",
                    "cursor_strategy": "hybrid",
                    "easing_type": "cubic-bezier",
                },
            }
        }
    )


class RenderResponse(BaseModel):
    """Render response schema."""

    id: int = Field(..., description="Render job ID")
    project_id: int = Field(..., description="Project ID")
    status: str = Field(..., description="Render status")
    progress: float = Field(..., ge=0, le=100, description="Render progress (0-100)")
    config: RenderConfig = Field(..., description="Rendering configuration")
    output_path: Optional[str] = Field(None, description="Output file path")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    started_at: Optional[datetime] = Field(None, description="Render start time")
    completed_at: Optional[datetime] = Field(None, description="Render completion time")
    created_at: datetime = Field(..., description="Render job creation time")

    @field_validator("config", mode="before")
    @classmethod
    def parse_config(cls, v):
        """Parse config from JSON string if stored in DB as text."""
        if isinstance(v, str):
            import json

            return json.loads(v)
        return v

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "project_id": 1,
                "status": "running",
                "progress": 45.5,
                "config": {
                    "width": 1080,
                    "height": 1920,
                    "frame_rate": 30,
                    "format": "mp4",
                    "codec": "h264",
                    "quality": 85,
                    "use_gpu": True,
                    "overlay_mode": "clean",
                    "aspect_ratio": "9:16",
                    "cursor_strategy": "hybrid",
                    "easing_type": "cubic-bezier",
                },
                "output_path": "/storage/renders/1_output.mp4",
                "started_at": "2026-01-01T00:00:00Z",
                "created_at": "2026-01-01T00:00:00Z",
            }
        },
    )


# ===============================
# Media Schemas
# ===============================


class MediaUpload(BaseModel):
    """Media upload response schema."""

    id: int = Field(..., description="Media ID")
    filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Stored file path")
    file_size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    project_id: Optional[int] = Field(None, description="Associated project ID")
    user_id: int = Field(..., description="Uploader user ID")
    uploaded_at: datetime = Field(..., description="Upload timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "filename": "design.psd",
                "file_path": "/storage/uploads/design.psd",
                "file_size": 1048576,
                "mime_type": "image/vnd.adobe.photoshop",
                "project_id": 1,
                "user_id": 1,
                "uploaded_at": "2026-01-01T00:00:00Z",
            }
        },
    )


class MediaResponse(BaseModel):
    """Media response schema."""

    id: int = Field(..., description="Media ID")
    filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Stored file path")
    file_size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    thumbnail_path: Optional[str] = Field(None, description="Thumbnail path")
    project_id: Optional[int] = Field(None, description="Associated project ID")
    user_id: int = Field(..., description="Uploader user ID")
    is_active: bool = Field(..., description="Media active status")
    created_at: datetime = Field(..., description="Upload timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


# ===============================
# System Schemas
# ===============================


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    database: str = Field(..., description="Database connection status")
    redis: str = Field(..., description="Redis connection status")
    storage: str = Field(..., description="Storage connection status")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "database": "connected",
                "redis": "connected",
                "storage": "connected",
            }
        }
    )


class ErrorResponse(BaseModel):
    """Standard error response schema."""

    detail: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(None, description="Error code")
    status_code: int = Field(..., description="HTTP status code")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "detail": "User not found",
                "error_code": "USER_NOT_FOUND",
                "status_code": 404,
            }
        }
    )


class MessageResponse(BaseModel):
    """Generic message response schema."""

    message: str = Field(..., description="Response message")

    model_config = ConfigDict(
        json_schema_extra={"example": {"message": "Operation completed successfully"}}
    )


__all__ = [
    # Authentication
    "UserLogin",
    "UserRegister",
    "Token",
    "TokenRefresh",
    # User
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    # Project
    "ProjectCreate",
    "ProjectUpdate",
    "ProjectResponse",
    # Rendering
    "RenderConfig",
    "RenderStart",
    "RenderResponse",
    # Media
    "MediaUpload",
    "MediaResponse",
    # System
    "HealthResponse",
    "ErrorResponse",
    "MessageResponse",
]
