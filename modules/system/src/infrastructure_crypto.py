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
        hash_obj.update(salted_password.encode('utf-8'))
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
            salt, stored_hash = hashed_password.split(':', 1)
            
            # Hash the plain password with the same salt
            test_hash = CryptographyHelper.hash_password(plain_password, salt)
            _, test_hash_only = test_hash.split(':', 1)
            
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
        
        return secrets.token_hex(length // 2) if length % 2 == 0 else secrets.token_hex(length // 2)[:-1]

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
        encrypted = ''.join(chr(ord(c) ^ ord(k)) for c, k in zip(text, cycle(key)))
        return encrypted.encode('utf-8').hex()

    @staticmethod
    def simple_decrypt(encrypted_hex: str, key: str) -> str:
        """
        Simple XOR decryption for demonstration purposes.
        NOT SECURE for production use.
        """
        from itertools import cycle
        encrypted_bytes = bytes.fromhex(encrypted_hex)
        encrypted_text = encrypted_bytes.decode('utf-8', errors='ignore')
        return ''.join(chr(ord(c) ^ ord(k)) for c, k in zip(encrypted_text, cycle(key)))


# Create a default instance for easy import
crypto = CryptographyHelper()
