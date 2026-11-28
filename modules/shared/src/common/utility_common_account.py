"""Account management helpers for PSD Timelapse (utility layer)."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.utility_common_filesystem import BASE_DIR_MODE


ACCOUNTS_FILE_MODE = 0o600
ACCOUNTS_DIR_MODE = 0o700


def accounts_path() -> Path:
    return XDGPaths.config_dir() / "accounts.json"


def _hash_password(password: str) -> str:
    try:
        import bcrypt

        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    except Exception:  # noqa: BLE001
        pass
    try:
        from passlib.hash import bcrypt as passlib_bcrypt

        return passlib_bcrypt.hash(password)
    except Exception:  # noqa: BLE001
        pass
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200000)
    return "pbkdf2$" + salt.hex() + "$" + digest.hex()


def _verify_password(password: str, hashed: str) -> bool:
    if hashed.startswith("$2"):
        try:
            import bcrypt

            return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
        except Exception:  # noqa: BLE001
            try:
                from passlib.hash import bcrypt as passlib_bcrypt

                return passlib_bcrypt.verify(password, hashed)
            except Exception:  # noqa: BLE001
                return False
    if hashed.startswith("pbkdf2$"):
        parts = hashed.split("$")
        salt = bytes.fromhex(parts[1])
        digest = bytes.fromhex(parts[2])
        calc = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200000)
        return secrets.compare_digest(calc, digest)
    return False


def _ensure_dir() -> None:
    d = XDGPaths.config_dir()
    d.mkdir(mode=ACCOUNTS_DIR_MODE, parents=True, exist_ok=True)
    try:
        os.chmod(d, ACCOUNTS_DIR_MODE)
    except OSError:
        pass


def load_accounts() -> dict[str, str]:
    path = accounts_path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items()}


def save_accounts(accounts: dict[str, str]) -> None:
    _ensure_dir()
    path = accounts_path()
    path.write_text(json.dumps(accounts, indent=2), encoding="utf-8")
    os.chmod(path, ACCOUNTS_FILE_MODE)


def create_account(username: str, password: str) -> None:
    accounts = load_accounts()
    accounts[username] = _hash_password(password)
    save_accounts(accounts)


def delete_account(username: str) -> bool:
    accounts = load_accounts()
    if username not in accounts:
        return False
    del accounts[username]
    save_accounts(accounts)
    return True


def list_usernames() -> list[str]:
    return sorted(load_accounts().keys())


def verify_login(username: str, password: str) -> bool:
    accounts = load_accounts()
    hashed = accounts.get(username)
    if hashed is not None:
        return _verify_password(password, hashed)
    # env fallback
    env_user = os.environ.get("PSD_AUTH_USERNAME", "").strip()
    env_hash = os.environ.get("PSD_AUTH_PASSWORD_HASH", "").strip()
    if env_user and env_hash and username == env_user:
        return _verify_password(password, env_hash)
    return False


__all__ = [
    "ACCOUNTS_FILE_MODE",
    "ACCOUNTS_DIR_MODE",
    "accounts_path",
    "create_account",
    "delete_account",
    "list_usernames",
    "load_accounts",
    "save_accounts",
    "verify_login",
]
