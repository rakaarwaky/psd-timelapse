"""
Module: encryption_service.py

Tujuan:
    Enkripsi dan dekripsi data sensitif (at rest).

Masalah:
    Beberapa data proyek atau konfigurasi mungkin bersifat sensitif dan tidak boleh disimpan dalam plain text di database.

Solusi:
    Implementasi EncryptionService menggunakan Fernet (Symmetric Encryption) dengan derivasi key PBKDF2.
"""

import base64
import secrets
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Import from Platform
from src.infrastructure._01_platform._01_config import config
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    Logger_Structured,
)

logger = Logger_Structured(__name__)


class EncryptionService:
    """Service for encrypting/decrypting sensitive data at rest."""

    def __init__(self, key: Optional[str] = None):
        self._key_override = key
        self.key = None
        self.fernet = None

    def initialize(self):
        if self.fernet:
            return

        self.key = self._key_override or config.get("ENCRYPTION_KEY")
        self.fernet = self._create_fernet()

    def _ensure_init(self):
        if not self.fernet:
            self.initialize()

    def _create_fernet(self) -> Fernet:
        """Derive a Fernet key using PBKDF2."""
        salt = b"aes_persistence_salt"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        derived_key = base64.urlsafe_b64encode(kdf.derive(self.key.encode()))
        return Fernet(derived_key)

    def encrypt(self, data: str) -> str:
        """Encrypt a string for storage."""
        self._ensure_init()
        if not data:
            return data
        try:
            encrypted = self.fernet.encrypt(data.encode())
            return encrypted.decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise

    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt a string from storage."""
        self._ensure_init()
        if not encrypted_data:
            return encrypted_data
        try:
            decrypted = self.fernet.decrypt(encrypted_data.encode())
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise

    def encrypt_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Encrypt all string values in a dictionary."""
        encrypted = {}
        for key, value in data.items():
            if isinstance(value, str):
                encrypted[key] = self.encrypt(value)
            elif isinstance(value, dict):
                encrypted[key] = self.encrypt_dict(value)
            else:
                encrypted[key] = value
        return encrypted

    @staticmethod
    def generate_token(length: int = 32) -> str:
        """Generate a secure random token."""
        return secrets.token_urlsafe(length)


# Singleton
encryption_service = EncryptionService()
