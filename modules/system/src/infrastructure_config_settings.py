"""
Module: Config_Settings.py

Tujuan:
    Definisi skema dan nilai default untuk seluruh konfigurasi platform.

Masalah:
    Pencampuran konfigurasi di berbagai tempat dapat menyebabkan inkonsistensi dan sulitnya debugging.

Solusi:
    Menggunakan Pydantic BaseSettings untuk mendefinisikan semua variabel environment (DB, S3, Security, dll) dalam satu skema tervalidasi.
"""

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
