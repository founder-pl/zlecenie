"""
Zlecenie.net - Users Endpoints
"""
from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user, TokenData, get_password_hash, verify_password
from app.models import User, UserStatus, UserType, VerificationStatus
from app.schemas import (
    UserResponse, UserProfileUpdate, UserPublicProfile, MessageResponse
)
from app.services import verification_service
from app.tasks import verify_business

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_my_profile(
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's full profile."""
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


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    profile_data: UserProfileUpdate,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update current user's profile."""
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Użytkownik nie znaleziony"
        )
    
    # Update fields
    update_data = profile_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    # Update display name if first/last name changed
    if "first_name" in update_data or "last_name" in update_data:
        user.display_name = f"{user.first_name} {user.last_name}"
    
    await db.commit()
    await db.refresh(user)
    
    return UserResponse.model_validate(user)


@router.post("/me/avatar", response_model=MessageResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload user avatar."""
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dozwolone formaty: JPEG, PNG, WebP"
        )
    
    # Validate file size (max 5MB)
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maksymalny rozmiar pliku: 5MB"
        )
    
    # In production, upload to S3/GCS and get URL
    # For now, save locally
    import os
    from app.core.config import settings
    
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"{current_user.user_id}.{ext}"
    filepath = os.path.join(settings.UPLOAD_DIR, "avatars", filename)
    
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    with open(filepath, "wb") as f:
        f.write(contents)
    
    # Update user avatar URL
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one()
    user.avatar_url = f"/uploads/avatars/{filename}"
    
    await db.commit()
    
    return MessageResponse(message="Avatar został zaktualizowany")


@router.post("/me/change-password", response_model=MessageResponse)
async def change_password(
    current_password: str,
    new_password: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Change user password."""
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Użytkownik nie znaleziony"
        )
    
    # Verify current password
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nieprawidłowe obecne hasło"
        )
    
    # Validate new password
    if len(new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nowe hasło musi mieć minimum 8 znaków"
        )
    
    user.password_hash = get_password_hash(new_password)
    await db.commit()
    
    return MessageResponse(message="Hasło zostało zmienione")


@router.post("/me/verify-business", response_model=MessageResponse)
async def request_business_verification(
    nip: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Request business verification by NIP."""
    # Validate NIP
    is_valid, result = verification_service.validate_nip(nip)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result
        )
    
    # Get user
    user_result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = user_result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Użytkownik nie znaleziony"
        )
    
    if user.verification_status == VerificationStatus.VERIFIED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Konto jest już zweryfikowane"
        )
    
    # Update NIP and set verification pending
    user.nip = result
    user.verification_status = VerificationStatus.PENDING
    user.user_type = UserType.BUSINESS
    
    await db.commit()
    
    # Queue background verification task
    verify_business.delay(str(user.id), result)
    
    return MessageResponse(
        message="Weryfikacja została rozpoczęta. Otrzymasz powiadomienie o wyniku."
    )


@router.get("/{user_id}", response_model=UserPublicProfile)
async def get_user_profile(
    user_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get public profile of a user."""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user or user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Użytkownik nie znaleziony"
        )
    
    return UserPublicProfile(
        id=user.id,
        display_name=user.display_name or user.email.split("@")[0],
        avatar_url=user.avatar_url,
        bio=user.bio,
        user_type=user.user_type.value,
        verification_status=user.verification_status.value,
        company_name=user.company_name,
        company_city=user.company_city,
        rating_as_contractor=float(user.rating_as_contractor or 0),
        reviews_count=user.reviews_count,
        orders_completed=user.orders_completed,
        created_at=user.created_at
    )


@router.get("/{user_id}/orders")
async def get_user_orders(
    user_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get public orders created by user."""
    from app.models import Order, OrderStatus
    
    result = await db.execute(
        select(Order).where(
            Order.client_id == user_id,
            Order.status.in_([OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS, OrderStatus.COMPLETED])
        ).order_by(Order.created_at.desc()).limit(10)
    )
    orders = result.scalars().all()
    
    return {
        "orders": [
            {
                "id": o.id,
                "reference_number": o.reference_number,
                "title": o.title,
                "status": o.status.value,
                "budget_min": float(o.budget_min) if o.budget_min else None,
                "budget_max": float(o.budget_max) if o.budget_max else None,
                "created_at": o.created_at.isoformat()
            }
            for o in orders
        ]
    }
