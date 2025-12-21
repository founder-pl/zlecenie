"""
Zlecenie.net - Authentication Endpoints
"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import (
    verify_password, get_password_hash, create_token_pair,
    verify_refresh_token, get_current_user, TokenData
)
from app.models import User, UserStatus, UserType, VerificationStatus
from app.schemas import (
    LoginRequest, RegisterRequest, TokenResponse, RefreshTokenRequest,
    UserResponse, MessageResponse
)
from app.services import verification_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user."""
    # Check if email already exists
    result = await db.execute(
        select(User).where(User.email == request.email.lower())
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email jest już zarejestrowany"
        )
    
    # Validate NIP for business users
    if request.user_type == "business" and request.nip:
        is_valid, nip_result = verification_service.validate_nip(request.nip)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=nip_result
            )
        request.nip = nip_result
    
    # Create user
    user = User(
        email=request.email.lower(),
        password_hash=get_password_hash(request.password),
        first_name=request.first_name,
        last_name=request.last_name,
        display_name=f"{request.first_name} {request.last_name}",
        phone=request.phone,
        user_type=UserType.BUSINESS if request.user_type == "business" else UserType.PRIVATE,
        status=UserStatus.ACTIVE,  # In production, would be PENDING until email verified
        company_name=request.company_name,
        nip=request.nip
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Generate tokens
    token_pair = create_token_pair(
        user_id=str(user.id),
        email=user.email,
        user_type=user.user_type.value
    )
    
    return TokenResponse(
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
        expires_in=60 * 24 * 60,  # 24 hours in seconds
        user=UserResponse.model_validate(user)
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Login with email and password."""
    # Find user
    result = await db.execute(
        select(User).where(User.email == request.email.lower())
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nieprawidłowy email lub hasło"
        )
    
    # Check if locked
    if user.locked_until and user.locked_until > datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Konto jest tymczasowo zablokowane. Spróbuj ponownie później."
        )
    
    # Verify password
    if not verify_password(request.password, user.password_hash):
        user.failed_login_attempts += 1
        
        # Lock after 5 failed attempts
        if user.failed_login_attempts >= 5:
            from datetime import timedelta
            user.locked_until = datetime.utcnow() + timedelta(minutes=15)
        
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nieprawidłowy email lub hasło"
        )
    
    # Check status
    if user.status == UserStatus.BANNED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Konto zostało zablokowane"
        )
    
    if user.status == UserStatus.SUSPENDED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Konto jest zawieszone"
        )
    
    # Reset failed attempts and update login info
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = http_request.client.host if http_request.client else None
    
    await db.commit()
    
    # Generate tokens
    token_pair = create_token_pair(
        user_id=str(user.id),
        email=user.email,
        user_type=user.user_type.value
    )
    
    return TokenResponse(
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
        expires_in=60 * 24 * 60,
        user=UserResponse.model_validate(user)
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token."""
    token_data = verify_refresh_token(request.refresh_token)
    
    # Get user
    result = await db.execute(
        select(User).where(User.id == token_data.user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user or user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Użytkownik nie istnieje lub jest nieaktywny"
        )
    
    # Generate new tokens
    token_pair = create_token_pair(
        user_id=str(user.id),
        email=user.email,
        user_type=user.user_type.value
    )
    
    return TokenResponse(
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
        expires_in=60 * 24 * 60,
        user=UserResponse.model_validate(user)
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user information."""
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Użytkownik nie znaleziony"
        )
    
    return UserResponse.model_validate(user)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: TokenData = Depends(get_current_user)
):
    """Logout current user."""
    # In production, would invalidate refresh token in Redis
    return MessageResponse(message="Wylogowano pomyślnie")
