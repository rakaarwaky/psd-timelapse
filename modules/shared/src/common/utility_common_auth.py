"""Opt-in bearer/CSRF authorization for mutating API calls (utility layer).

The local profile binds loopback and trusts every caller, so these checks are
inert until the operator configures a token. Once ``PSD_API_AUTH_TOKEN`` (and
optionally ``PSD_API_CSRF_TOKEN``) is set, every mutating route — inspect,
upload, render — must present the matching ``Authorization: Bearer <token>``
header, and, when a CSRF token is configured, the matching ``X-CSRF-Token``
header. A missing or wrong value is answered ``401``/``403`` before any work.

Stateless and environment-driven: each call reads the configured secret and
compares it in constant time. A utility may import only Taxonomy (AES201), so
the env-var names live in Taxonomy and are imported here.

Password hashing is also handled here. ``PSD_AUTH_PASSWORD_HASH`` stores a
hash produced by ``hash_password``. Verification tries bcrypt, then passlib,
then falls back to hashlib.scrypt / pbkdf2_hmac — whichever the runtime
provides. The constant-time comparison is always enforced via
``hmac.compare_digest``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from typing import Final

from modules.shared.src.system.taxonomy_system_auth_vo import (
    AUTH_PASSWORD_HASH_ENV_VAR,
    AUTH_TOKEN_ENV_VAR,
    AUTH_USERNAME_ENV_VAR,
    CSRF_TOKEN_ENV_VAR,
)

#: Header carrying the bearer token on the request.
BEARER_PREFIX = "Bearer "

#: scrypt parameters — chosen to stay within OpenSSL's default memory limit
#: (32 MB) so hashlib.scrypt never raises on a stock build.
_SCRYPT_N: Final = 16384
_SCRYPT_R: Final = 8
_SCRYPT_P: Final = 1
_SCRYPT_DKLEN: Final = 32
_SCRYPT_SALT_BYTES: Final = 16

#: Marker prefixes so verify_password knows which algorithm produced a hash.
_SCRYPT_PREFIX: Final = "scrypt$"
_PBKDF2_PREFIX: Final = "pbkdf2_sha256$"


def _configured(name: str) -> str:
    """Return the trimmed operator-configured secret, or "" when unset."""
    return os.environ.get(name, "").strip()


def _constant_time_equals(expected: str, provided: str) -> bool:
    """Compare two secrets without leaking length or content through timing."""
    return hmac.compare_digest(expected.encode("utf-8"), provided.encode("utf-8"))


def bearer_token_valid(authorization_header: str, expected_token: str) -> bool:
    """Return True when the Authorization header carries the expected token."""
    if not expected_token:
        return True
    if not authorization_header.startswith(BEARER_PREFIX):
        return False
    provided = authorization_header[len(BEARER_PREFIX) :].strip()
    return bool(provided) and _constant_time_equals(expected_token, provided)


def csrf_token_valid(csrf_header: str, expected_csrf: str) -> bool:
    """Return True when the CSRF header carries the expected token."""
    if not expected_csrf:
        return True
    return bool(csrf_header) and _constant_time_equals(
        expected_csrf, csrf_header.strip()
    )


def configured_auth_token() -> str:
    """Return the configured bearer token, or "" when auth is off."""
    return _configured(AUTH_TOKEN_ENV_VAR)


def configured_csrf_token() -> str:
    """Return the configured CSRF token, or "" when CSRF is off."""
    return _configured(CSRF_TOKEN_ENV_VAR)


def configured_auth_username() -> str:
    """Return the configured login username, or "" when login is off."""
    return _configured(AUTH_USERNAME_ENV_VAR)


def configured_password_hash() -> str:
    """Return the configured password hash, or "" when login is off."""
    return _configured(AUTH_PASSWORD_HASH_ENV_VAR)


def login_configured() -> bool:
    """Return True when both username and password hash are set."""
    return bool(configured_auth_username() and configured_password_hash())


def has_parent_traversal(raw_path: str) -> bool:
    """Return True when a path carries a ``..`` segment that climbs a level.

    A server-side inspect reads whatever local file the caller names, so a
    ``..`` segment is the classic way to walk out of an intended directory.
    Absolute paths without ``..`` (a tmp file, a repo fixture) stay valid;
    only an explicit parent reference is refused. ``.`` segments are harmless
    and ignored.
    """
    normalized = raw_path.replace("\\", "/")
    return any(segment == ".." for segment in normalized.split("/"))


# ── Password hashing / verification ──────────────────────


def hash_password(password: str) -> str:
    """Hash a plaintext password using the strongest available algorithm.

    Tries bcrypt first, then passlib, then falls back to hashlib.scrypt.
    The returned string is a self-describing hash that ``verify_password``
    can check without knowing which algorithm produced it.
    """
    try:
        import bcrypt  # type: ignore[import-not-found]

        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    except ImportError:
        pass

    try:
        from passlib.hash import bcrypt as passlib_bcrypt  # type: ignore[import-not-found]

        return passlib_bcrypt.using(rounds=12).hash(password)
    except ImportError:
        pass

    salt = os.urandom(_SCRYPT_SALT_BYTES)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    hash_b64 = base64.b64encode(derived).decode("ascii")
    return f"{_SCRYPT_PREFIX}{salt_b64}${hash_b64}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Return True when *password* matches *stored_hash*.

    Supports bcrypt, passlib, scrypt (hashlib), and pbkdf2_sha256 hashes.
    The comparison is always constant-time.
    """
    if not stored_hash:
        return False

    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
        return _verify_bcrypt(password, stored_hash)

    if stored_hash.startswith(_SCRYPT_PREFIX):
        return _verify_scrypt(password, stored_hash)

    if stored_hash.startswith(_PBKDF2_PREFIX):
        return _verify_pbkdf2(password, stored_hash)

    # passlib may produce other formats; try passlib as a catch-all.
    return _verify_passlib(password, stored_hash)


def _verify_bcrypt(password: str, stored_hash: str) -> bool:
    try:
        import bcrypt  # type: ignore[import-not-found]

        return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
    except ImportError:
        pass
    return _verify_passlib(password, stored_hash)


def _verify_scrypt(password: str, stored_hash: str) -> bool:
    try:
        _, rest = stored_hash.split("$", 1)
        salt_b64, hash_b64 = rest.split("$", 1)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=_SCRYPT_N,
            r=_SCRYPT_R,
            p=_SCRYPT_P,
            dklen=len(expected),
        )
        return hmac.compare_digest(derived, expected)
    except (ValueError, TypeError):
        return False


def _verify_pbkdf2(password: str, stored_hash: str) -> bool:
    try:
        _, rest = stored_hash.split("$", 1)
        iterations_str, salt_b64, hash_b64 = rest.split("$", 2)
        iterations = int(iterations_str)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        derived = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        )
        return hmac.compare_digest(derived, expected)
    except (ValueError, TypeError):
        return False


def _verify_passlib(password: str, stored_hash: str) -> bool:
    try:
        from passlib.hash import bcrypt as passlib_bcrypt  # type: ignore[import-not-found]

        return passlib_bcrypt.verify(password, stored_hash)
    except (ImportError, ValueError, TypeError):
        return False


__all__ = [
    "BEARER_PREFIX",
    "bearer_token_valid",
    "configured_auth_token",
    "configured_auth_username",
    "configured_csrf_token",
    "configured_password_hash",
    "csrf_token_valid",
    "has_parent_traversal",
    "hash_password",
    "login_configured",
    "verify_password",
]
