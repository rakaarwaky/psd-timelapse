"""
Module: auth.py

Tujuan:
    Manajemen otentikasi dan otorisasi (API Keys, JWT).

Masalah:
    Kebutuhan mengamankan endpoint dan memverifikasi identitas pengguna atau service lain.

Solusi:
    AuthManager yang menangani pembuatan/verifikasi token JWT dan perbandingan API key yang aman.
"""
import base64
import hashlib
import json
import time
from typing import Dict, Optional, Union

try:
    from src.infrastructure._01_platform._01_config import Config_Loader
    config = Config_Loader.config
except ImportError:
    config = None
    print("Warning: Config module not found")

try:
    import jwt
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False
    print("Warning: PyJWT not installed. JWT functionality limited.")


class AuthManager:
    """
    Authentication and authorization manager.
    Handles API keys, JWT tokens, and basic authentication.
    """

    def __init__(self):
        """Initialize AuthManager with configuration."""
        if config:
            self.api_key = config.get("security.api_key", "default-key-change-in-production")
            self.jwt_secret = config.get("security.jwt_secret", "default-jwt-secret-change-in-production")
            self.jwt_algorithm = config.get("security.jwt_algorithm", "HS256")
            self.token_expiry = config.get("security.token_expiry_hours", 24) * 3600
        else:
            self.api_key = "default-key-change-in-production"
            self.jwt_secret = "default-jwt-secret-change-in-production"
            self.jwt_algorithm = "HS256"
            self.token_expiry = 24 * 3600

    def verify_api_key(self, api_key: str) -> bool:
        """
        Verify if the provided API key matches the configured one.
        
        Args:
            api_key: The API key to verify
            
        Returns:
            bool: True if valid, False otherwise
        """
        if not api_key:
            return False
        
        # Use constant-time comparison to prevent timing attacks
        from .crypto import crypto
        stored_hash = crypto.hash_password(self.api_key)[:64]  # Get hash part only
        provided_hash = crypto.hash_password(api_key)[:64]
        
        # secrets.compare_digest for constant-time comparison
        import secrets
        return secrets.compare_digest(stored_hash, provided_hash)

    def create_jwt(self, payload: Dict, expires_in: Optional[int] = None) -> str:
        """
        Create a JWT token with the given payload.
        
        Args:
            payload: Dictionary of claims to include in the JWT
            expires_in: Expiry time in seconds (defaults to configured value)
            
        Returns:
            str: JWT token
        """
        if not JWT_AVAILABLE:
            return self._create_basic_token(payload)
        
        # Create a copy of payload to avoid modifying the original
        token_payload = payload.copy()
        
        # Set expiration
        if expires_in is None:
            expires_in = self.token_expiry
        
        token_payload['exp'] = int(time.time()) + expires_in
        token_payload['iat'] = int(time.time())
        
        try:
            token = jwt.encode(
                token_payload,
                self.jwt_secret,
                algorithm=self.jwt_algorithm
            )
            return token
        except Exception as e:
            print(f"Error creating JWT: {e}")
            return self._create_basic_token(payload)

    def verify_jwt(self, token: str) -> Union[Dict, None]:
        """
        Verify a JWT token and return its payload if valid.
        
        Args:
            token: JWT token to verify
            
        Returns:
            Union[Dict, None]: Payload if valid, None otherwise
        """
        if not JWT_AVAILABLE:
            return self._verify_basic_token(token)
        
        try:
            payload = jwt.decode(
                token,
                self.jwt_secret,
                algorithms=[self.jwt_algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            print("JWT token has expired")
            return None
        except jwt.InvalidTokenError as e:
            print(f"Invalid JWT token: {e}")
            return None

    def _create_basic_token(self, payload: Dict) -> str:
        """
        Create a basic token (fallback when JWT is not available).
        NOT SECURE for production - only for demonstration.
        """
        # Add timestamp
        payload['timestamp'] = int(time.time())
        
        # Convert to JSON and base64 encode
        json_str = json.dumps(payload)
        encoded = base64.urlsafe_b64encode(json_str.encode('utf-8')).decode('utf-8')
        
        # Add simple signature (for demo only)
        signature = hashlib.sha256((encoded + self.jwt_secret).encode('utf-8')).hexdigest()[:16]
        
        return f"{encoded}.{signature}"

    def _verify_basic_token(self, token: str) -> Union[Dict, None]:
        """
        Verify a basic token (fallback when JWT is not available).
        NOT SECURE for production - only for demonstration.
        """
        try:
            parts = token.split('.')
            if len(parts) != 2:
                return None
            
            encoded, signature = parts
            
            # Verify signature
            expected_signature = hashlib.sha256((encoded + self.jwt_secret).encode('utf-8')).hexdigest()[:16]
            if not secrets.compare_digest(signature, expected_signature):
                return None
            
            # Decode payload
            json_str = base64.urlsafe_b64decode(encoded + '==').decode('utf-8')
            payload = json.loads(json_str)
            
            # Check expiration (if present)
            if 'timestamp' in payload:
                age = time.time() - payload['timestamp']
                if age > self.token_expiry:
                    return None
            
            return payload
        except Exception:
            return None

    def create_api_key(self, identifier: str) -> str:
        """
        Create a new API key for the given identifier.
        
        Args:
            identifier: Unique identifier for the API key
            
        Returns:
            str: Generated API key
        """
        import secrets
        from .crypto import crypto
        
        # Generate a secure random key
        key = crypto.generate_token(32)
        
        # Store the hash of the key (in production, this would go to a database)
        key_hash = crypto.hash_password(key)
        
        # In production, store identifier:key_hash in a secure database
        print(f"API Key created for {identifier}: {key}")
        print(f"Store this hash in your database: {key_hash}")
        
        return key

    def validate_permissions(self, token_payload: Dict, required_permissions: list) -> bool:
        """
        Validate if token payload has required permissions.
        
        Args:
            token_payload: Decoded JWT payload
            required_permissions: List of required permission strings
            
        Returns:
            bool: True if all permissions are present
        """
        if not token_payload:
            return False
        
        user_permissions = token_payload.get('permissions', [])
        
        # Check if all required permissions are present
        return all(perm in user_permissions for perm in required_permissions)


# Create a default instance for easy import
auth_manager = AuthManager()
