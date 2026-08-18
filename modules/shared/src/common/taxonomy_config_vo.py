"""Shared system configuration value objects and loader."""

import logging
import os
import secrets
from typing import Any, Dict, Literal, Optional

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class PlatformConfig(BaseSettings):
    """
    Schema validasi konfigurasi menggunakan Pydantic.
    """

    model_config = SettingsConfigDict(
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
    VIDEO_DEFAULT_FPS: int = 30

    VIDEO_DEFAULT_CODEC: str = "mpeg4"
    VIDEO_DEFAULT_FORMAT: str = "mp4"

    @field_validator("DB_PORT", mode="before")
    @classmethod
    def parse_port(cls, v):
        if isinstance(v, str):
            return int(v)
        return v