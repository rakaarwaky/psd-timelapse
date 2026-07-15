"""
Module: crypto.py

Tujuan:
    Helper fungsi kriptografi dasar.

Masalah:
    Kebutuhan akan hashing password dan enkripsi sederhana dalam satu titik akses platform.

Solusi:
    Wrapper CryptographyHelper untuk operasi hash SHA256 dan XOR encryption demo.
"""

import hashlib
import os
import secrets
from typing import Optional


class CryptographyHelper:
    """
    Basic cryptographic helper functions.
    Note: For production, use proper libraries like bcrypt or argon2.
    """

    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> str:
        """
        Hash a password using SHA256 (for demo purposes only).
        In production, use bcrypt or argon2.
        """
        if salt is None:
            salt = secrets.token_hex(16)

        # Combine salt and password
        salted_password = salt + password

        # Create hash
        hash_obj = hashlib.sha256()
        hash_obj.update(salted_password.encode("utf-8"))
        password_hash = hash_obj.hexdigest()

        # Return salt:hash format for verification
        return f"{salt}:{password_hash}"

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.
        """
        try:
            # Extract salt from stored hash
            salt, stored_hash = hashed_password.split(":", 1)

            # Hash the plain password with the same salt
            test_hash = CryptographyHelper.hash_password(plain_password, salt)
            _, test_hash_only = test_hash.split(":", 1)

            # Compare
            return secrets.compare_digest(stored_hash, test_hash_only)
        except (ValueError, AttributeError):
            return False

    @staticmethod
    def generate_token(length: int = 32) -> str:
        """
        Generate a cryptographically secure random token.
        """
        if length < 16:
            raise ValueError("Token length must be at least 16 characters")

        return (
            secrets.token_hex(length // 2)
            if length % 2 == 0
            else secrets.token_hex(length // 2)[:-1]
        )

    @staticmethod
    def generate_secure_random_bytes(num_bytes: int = 32) -> bytes:
        """
        Generate cryptographically secure random bytes.
        """
        return secrets.token_bytes(num_bytes)

    @staticmethod
    def simple_encrypt(text: str, key: str) -> str:
        """
        Simple XOR encryption for demonstration purposes.
        NOT SECURE for production use.
        """
        # This is a demo only - use proper encryption like AES in production
        from itertools import cycle

        encrypted = "".join(chr(ord(c) ^ ord(k)) for c, k in zip(text, cycle(key)))
        return encrypted.encode("utf-8").hex()

    @staticmethod
    def simple_decrypt(encrypted_hex: str, key: str) -> str:
        """
        Simple XOR decryption for demonstration purposes.
        NOT SECURE for production use.
        """
        from itertools import cycle

        encrypted_bytes = bytes.fromhex(encrypted_hex)
        encrypted_text = encrypted_bytes.decode("utf-8", errors="ignore")
        return "".join(chr(ord(c) ^ ord(k)) for c, k in zip(encrypted_text, cycle(key)))


# Create a default instance for easy import
crypto = CryptographyHelper()


# ---- from infrastructure_encryption_service.py ----


import base64
import secrets
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Import from Platform
from modules.system.src.infrastructure_env import config
from modules.system.src.infrastructure_structured_logger import Logger_Structured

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
