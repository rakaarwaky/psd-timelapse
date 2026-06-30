"""
Module: auth_guard.py

Tujuan:
    Middleware keamanan untuk proteksi endpoint API.

Masalah:
    Endpoint API publik harus dilindungi dari akses yang tidak sah untuk mencegah penyalahgunaan resource rendering.

Solusi:
    Mengimplementasikan pemeriksaan token/kredensial pada setiap request yang masuk ke API orchestrator.
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from src.infrastructure._01_platform._01_config import config

# Config
SECRET_KEY = config.get("JWT_SECRET")
ALGORITHM = "HS256"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


async def verify_token(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return payload
