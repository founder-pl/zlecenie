"""
Zlecenie.net - Offers Endpoints
"""
from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user, TokenData
from app.core.config import settings
from app.models import Order, OrderStatus, Offer, OfferStatus, User, UserType, VerificationStatus
from app.schemas import (
    OfferCreate, OfferResponse, OfferListResponse,
    UserPublicProfile, MessageResponse
)

router = APIRouter(prefix="/offers", tags=["Offers"])


@router.get("/order/{order_id}", response_model=OfferListResponse)
async def list_order_offers(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """List all offers for an order (only for order owner)."""
    # Get order
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    # Only owner can see all offers
    if str(order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tylko właściciel zlecenia może przeglądać oferty"
        )
    
    # Get offers
    result = await db.execute(
        select(Offer)
        .where(Offer.order_id == order_id)
        .options(selectinload(Offer.contractor))
        .order_by(Offer.created_at.desc())
    )
    offers = result.scalars().all()
    
    offer_responses = [_offer_to_response(offer) for offer in offers]
    
    return OfferListResponse(offers=offer_responses, total=len(offer_responses))


@router.get("/my", response_model=OfferListResponse)
async def list_my_offers(
    status_filter: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """List current user's offers."""
    query = select(Offer).where(Offer.contractor_id == current_user.user_id)
    
    if status_filter:
        query = query.where(Offer.status == OfferStatus(status_filter))
    
    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Pagination
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)
    query = query.options(selectinload(Offer.contractor), selectinload(Offer.order))
    query = query.order_by(Offer.created_at.desc())
    
    result = await db.execute(query)
    offers = result.scalars().all()
    
    offer_responses = [_offer_to_response(offer) for offer in offers]
    
    return OfferListResponse(offers=offer_responses, total=total)


@router.post("/order/{order_id}", response_model=OfferResponse, status_code=status.HTTP_201_CREATED)
async def create_offer(
    order_id: UUID,
    offer_data: OfferCreate,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Create an offer for an order."""
    # Get order
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    # Check if order is accepting offers
    if not order.can_receive_offers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="To zlecenie nie przyjmuje już ofert"
        )
    
    # Can't offer on own order
    if str(order.client_id) == current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nie możesz składać ofert na własne zlecenia"
        )
    
    # Get contractor
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    contractor = result.scalar_one_or_none()
    
    if not contractor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Użytkownik nie znaleziony"
        )
    
    # Check requirements
    if order.requires_business and contractor.user_type == UserType.PRIVATE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="To zlecenie wymaga konta firmowego"
        )
    
    if order.requires_verified and contractor.verification_status != VerificationStatus.VERIFIED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="To zlecenie wymaga zweryfikowanego konta"
        )
    
    if order.min_rating and contractor.rating_as_contractor < order.min_rating:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"To zlecenie wymaga minimalnej oceny {order.min_rating}"
        )
    
    # Check if already offered
    result = await db.execute(
        select(Offer).where(
            Offer.order_id == order_id,
            Offer.contractor_id == current_user.user_id,
            Offer.status.in_([OfferStatus.PENDING, OfferStatus.ACCEPTED])
        )
    )
    existing_offer = result.scalar_one_or_none()
    
    if existing_offer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Już złożyłeś ofertę na to zlecenie"
        )
    
    # Create offer
    offer = Offer(
        order_id=order_id,
        contractor_id=contractor.id,
        message=offer_data.message,
        proposed_price=offer_data.proposed_price,
        price_type=offer_data.price_type,
        proposed_start_date=offer_data.proposed_start_date,
        proposed_duration=offer_data.proposed_duration,
        proposed_deadline=offer_data.proposed_deadline,
        milestones=[m.model_dump() for m in offer_data.milestones] if offer_data.milestones else None,
        status=OfferStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(hours=settings.OFFER_EXPIRY_HOURS)
    )
    
    db.add(offer)
    
    # Update order stats
    order.offers_count += 1
    if order.status == OrderStatus.PUBLISHED:
        order.status = OrderStatus.ACCEPTING_OFFERS
    
    # Update contractor stats
    contractor.offers_made += 1
    
    await db.commit()
    await db.refresh(offer)
    
    # Load contractor
    result = await db.execute(
        select(Offer)
        .where(Offer.id == offer.id)
        .options(selectinload(Offer.contractor))
    )
    offer = result.scalar_one()
    
    return _offer_to_response(offer)


@router.post("/{offer_id}/accept", response_model=MessageResponse)
async def accept_offer(
    offer_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Accept an offer (only by order owner)."""
    # Get offer with order
    result = await db.execute(
        select(Offer)
        .where(Offer.id == offer_id)
        .options(selectinload(Offer.order), selectinload(Offer.contractor))
    )
    offer = result.scalar_one_or_none()
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Oferta nie znaleziona"
        )
    
    # Check ownership
    if str(offer.order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tylko właściciel zlecenia może akceptować oferty"
        )
    
    # Check if can be accepted
    if not offer.can_be_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ta oferta nie może być zaakceptowana"
        )
    
    # Check if order already has accepted offer
    if offer.order.accepted_offer_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="To zlecenie ma już zaakceptowaną ofertę"
        )
    
    # Accept offer
    offer.status = OfferStatus.ACCEPTED
    offer.responded_at = datetime.utcnow()
    
    # Update order
    offer.order.accepted_offer_id = offer.id
    offer.order.contractor_id = offer.contractor_id
    offer.order.status = OrderStatus.IN_PROGRESS
    offer.order.escrow_amount = offer.proposed_price
    
    # Reject other pending offers
    result = await db.execute(
        select(Offer).where(
            Offer.order_id == offer.order_id,
            Offer.id != offer_id,
            Offer.status == OfferStatus.PENDING
        )
    )
    other_offers = result.scalars().all()
    
    for other_offer in other_offers:
        other_offer.status = OfferStatus.REJECTED
        other_offer.client_response = "Inna oferta została zaakceptowana"
        other_offer.responded_at = datetime.utcnow()
    
    # Update contractor stats
    offer.contractor.offers_accepted += 1
    
    await db.commit()
    
    return MessageResponse(
        message="Oferta została zaakceptowana. Wykonawca zostanie powiadomiony."
    )


@router.post("/{offer_id}/reject", response_model=MessageResponse)
async def reject_offer(
    offer_id: UUID,
    reason: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Reject an offer (only by order owner)."""
    result = await db.execute(
        select(Offer)
        .where(Offer.id == offer_id)
        .options(selectinload(Offer.order))
    )
    offer = result.scalar_one_or_none()
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Oferta nie znaleziona"
        )
    
    if str(offer.order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tylko właściciel zlecenia może odrzucać oferty"
        )
    
    if offer.status != OfferStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tylko oczekujące oferty mogą być odrzucone"
        )
    
    offer.status = OfferStatus.REJECTED
    offer.client_response = reason
    offer.responded_at = datetime.utcnow()
    
    await db.commit()
    
    return MessageResponse(message="Oferta została odrzucona")


@router.post("/{offer_id}/withdraw", response_model=MessageResponse)
async def withdraw_offer(
    offer_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Withdraw own offer."""
    result = await db.execute(
        select(Offer).where(Offer.id == offer_id)
    )
    offer = result.scalar_one_or_none()
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Oferta nie znaleziona"
        )
    
    if str(offer.contractor_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Możesz wycofać tylko własne oferty"
        )
    
    if offer.status != OfferStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tylko oczekujące oferty mogą być wycofane"
        )
    
    offer.status = OfferStatus.WITHDRAWN
    
    await db.commit()
    
    return MessageResponse(message="Oferta została wycofana")


def _offer_to_response(offer: Offer) -> OfferResponse:
    """Convert Offer model to OfferResponse."""
    return OfferResponse(
        id=offer.id,
        order_id=offer.order_id,
        message=offer.message,
        proposed_price=offer.proposed_price,
        price_type=offer.price_type,
        currency=offer.currency,
        proposed_start_date=offer.proposed_start_date,
        proposed_duration=offer.proposed_duration,
        proposed_deadline=offer.proposed_deadline,
        status=offer.status.value,
        milestones=offer.milestones,
        contractor=UserPublicProfile(
            id=offer.contractor.id,
            display_name=offer.contractor.display_name or offer.contractor.email.split("@")[0],
            avatar_url=offer.contractor.avatar_url,
            bio=offer.contractor.bio,
            user_type=offer.contractor.user_type.value,
            verification_status=offer.contractor.verification_status.value,
            company_name=offer.contractor.company_name,
            company_city=offer.contractor.company_city,
            rating_as_contractor=float(offer.contractor.rating_as_contractor or 0),
            reviews_count=offer.contractor.reviews_count,
            orders_completed=offer.contractor.orders_completed,
            created_at=offer.contractor.created_at
        ),
        client_response=offer.client_response,
        responded_at=offer.responded_at,
        created_at=offer.created_at,
        expires_at=offer.expires_at
    )
