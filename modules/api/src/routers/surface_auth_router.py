"""
Module: routers/auth_router.py

Tujuan:
    Authentication API endpoints untuk user management

Masalah:
    Butuh API endpoints untuk login, register, refresh token, dan logout

Solusi:
    Implementasi FastAPI router dengan JWT-based authentication
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.surfaces._00_api.database import get_db
from src.surfaces._00_api.models import (
    RefreshToken,
    User,
)
from src.surfaces._00_api.schemas import (
    Token,
    TokenRefresh,
    UserLogin,
    UserRegister,
    UserResponse,
)
from src.surfaces._00_api.security import (
    SecurityConfig,
    create_access_token,
    create_refresh_token,
    get_current_user,
    get_password_hash,
    verify_password,
    verify_token,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(user_data: UserRegister, db: Session = Depends(get_db)) -> Any:
    """
    Register a new user account.

    Creates a new user with email and password.
    Password will be hashed before storing in database.

    Args:
        user_data: User registration data
        db: Database session

    Returns:
        Created user information

    Raises:
        HTTPException: If email already registered
    """
    # Check if user already exists by email
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered"
        )

    # Create new user (map username to full_name if not provided)
    hashed_password = get_password_hash(user_data.password)
    display_name = (
        user_data.full_name or user_data.username or user_data.email.split("@")[0]
    )
    db_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=display_name,
        role="user",  # Default role
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user


@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: Session = Depends(get_db)) -> Any:
    """
    Authenticate user and return JWT tokens.

    Validates email and password, then returns access and refresh tokens.

    Args:
        user_data: User login credentials
        db: Database session

    Returns:
        JWT access and refresh tokens

    Raises:
        HTTPException: If credentials are invalid
    """
    # Find user by email or username
    identifier = user_data.email or user_data.username or ""
    user = (
        db.query(User)
        .filter((User.email == identifier) | (User.full_name == identifier))
        .first()
    )

    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email/username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive"
        )

    # Create tokens
    access_token_expires = timedelta(minutes=SecurityConfig.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id, "role": user.role},
        expires_delta=access_token_expires,
    )
    refresh_token = create_refresh_token(
        data={"sub": user.email, "user_id": user.id, "role": user.role}
    )

    # Store refresh token in database
    db_refresh_token = RefreshToken(
        token=refresh_token,
        user_id=user.id,
        expires_at=db.query(User)
        .filter(User.id == user.id)
        .first(),  # Will be updated in commit
    )

    # Calculate expiration time
    db_refresh_token.expires_at = datetime.now(timezone.utc) + timedelta(
        days=SecurityConfig.REFRESH_TOKEN_EXPIRE_DAYS
    )

    db.add(db_refresh_token)
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_data: TokenRefresh, db: Session = Depends(get_db)
) -> Any:
    """
    Refresh access token using refresh token.

    Validates refresh token and returns new access and refresh tokens.

    Args:
        refresh_data: Refresh token data
        db: Database session

    Returns:
        New JWT access and refresh tokens

    Raises:
        HTTPException: If refresh token is invalid or expired
    """
    # Verify refresh token
    try:
        payload = verify_token(refresh_data.refresh_token, token_type="refresh")
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        )

    # Check if refresh token exists in database and is not revoked
    db_token = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token == refresh_data.refresh_token,
            RefreshToken.is_revoked == False,
        )
        .first()
    )

    if not db_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token not found or revoked",
        )

    # Revoke old refresh token
    db_token.is_revoked = True
    db_token.revoked_at = datetime.now(timezone.utc)
    db.commit()

    # Get user
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    # Create new tokens
    access_token_expires = timedelta(minutes=SecurityConfig.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id, "role": user.role},
        expires_delta=access_token_expires,
    )
    new_refresh_token = create_refresh_token(
        data={"sub": user.email, "user_id": user.id, "role": user.role}
    )

    # Store new refresh token
    db_new_token = RefreshToken(
        token=new_refresh_token,
        user_id=user.id,
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=SecurityConfig.REFRESH_TOKEN_EXPIRE_DAYS),
    )

    db.add(db_new_token)
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(refresh_data: TokenRefresh, db: Session = Depends(get_db)) -> dict:
    """
    Logout user by revoking refresh token.

    Marks the refresh token as revoked, preventing further token refreshes.

    Args:
        refresh_data: Refresh token to revoke
        db: Database session
    """
    # Find and revoke refresh token
    db_token = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token == refresh_data.refresh_token,
            RefreshToken.is_revoked == False,
        )
        .first()
    )

    if db_token:
        db_token.is_revoked = True
        db_token.revoked_at = datetime.now(timezone.utc)
        db.commit()

    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
) -> Any:
    """
    Get current authenticated user information.

    Returns the user information for the currently authenticated user.

    Args:
        current_user: Current authenticated user (from JWT token)

    Returns:
        Current user information
    """
    # This endpoint will be implemented after we create proper user dependency
    # For now, it's a placeholder
    return current_user


__all__ = ["router"]
