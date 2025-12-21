"""
Zlecenie.net - Orders Endpoints
"""
from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user, get_current_user_optional, TokenData
import random
import string
from app.core.config import settings
from app.models import Order, OrderStatus, User, Category, UserType
from app.schemas import (
    OrderCreate, OrderUpdate, OrderResponse, OrderListResponse,
    OrderFilters, UserPublicProfile, CategoryResponse, MessageResponse,
    AIOrderAnalysis
)
from app.services import ai_service

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("", response_model=OrderListResponse)
async def list_orders(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    category_id: Optional[UUID] = None,
    category_slug: Optional[str] = None,
    city: Optional[str] = None,
    location_type: Optional[str] = None,
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None,
    urgency: Optional[str] = None,
    requires_business: Optional[bool] = None,
    min_quality_score: Optional[int] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    db: AsyncSession = Depends(get_db),
    current_user: Optional[TokenData] = Depends(get_current_user_optional)
):
    """List published orders with filters."""
    # Base query - only published orders
    query = select(Order).where(
        Order.status.in_([OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS]),
        or_(Order.expires_at.is_(None), Order.expires_at > datetime.utcnow())
    )
    
    # Apply filters
    if category_id:
        query = query.where(Order.category_id == category_id)
    
    if category_slug:
        subq = select(Category.id).where(Category.slug == category_slug)
        query = query.where(Order.category_id.in_(subq))
    
    if city:
        query = query.where(Order.city.ilike(f"%{city}%"))
    
    if location_type:
        query = query.where(Order.location_type == location_type)
    
    if budget_min is not None:
        query = query.where(Order.budget_max >= budget_min)
    
    if budget_max is not None:
        query = query.where(Order.budget_min <= budget_max)
    
    if urgency:
        query = query.where(Order.urgency == urgency)
    
    if requires_business is not None:
        query = query.where(Order.requires_business == requires_business)
    
    if min_quality_score is not None:
        query = query.where(Order.quality_score >= min_quality_score)
    
    if search:
        search_term = f"%{search}%"
        query = query.where(
            or_(
                Order.title.ilike(search_term),
                Order.description.ilike(search_term)
            )
        )
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Sorting
    sort_column = getattr(Order, sort_by, Order.created_at)
    if sort_order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())
    
    # Pagination
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)
    
    # Load relationships
    query = query.options(
        selectinload(Order.client),
        selectinload(Order.category)
    )
    
    result = await db.execute(query)
    orders = result.scalars().all()
    
    # Convert to response
    order_responses = []
    for order in orders:
        order_dict = {
            "id": order.id,
            "reference_number": order.reference_number,
            "title": order.title,
            "description": order.description,
            "requirements": order.requirements,
            "ai_summary": order.ai_summary,
            "quality_score": order.quality_score,
            "category": CategoryResponse.model_validate(order.category) if order.category else None,
            "budget_min": order.budget_min,
            "budget_max": order.budget_max,
            "budget_type": order.budget_type,
            "currency": order.currency,
            "location_type": order.location_type,
            "city": order.city,
            "deadline": order.deadline,
            "start_date": order.start_date,
            "estimated_duration": order.estimated_duration,
            "urgency": order.urgency,
            "status": order.status.value,
            "published_at": order.published_at,
            "expires_at": order.expires_at,
            "requires_business": order.requires_business,
            "requires_verified": order.requires_verified,
            "views_count": order.views_count,
            "offers_count": order.offers_count,
            "client": UserPublicProfile(
                id=order.client.id,
                display_name=order.client.display_name or order.client.email.split("@")[0],
                avatar_url=order.client.avatar_url,
                bio=order.client.bio,
                user_type=order.client.user_type.value,
                verification_status=order.client.verification_status.value,
                company_name=order.client.company_name,
                company_city=order.client.company_city,
                rating_as_contractor=float(order.client.rating_as_contractor or 0),
                reviews_count=order.client.reviews_count,
                orders_completed=order.client.orders_completed,
                created_at=order.client.created_at
            ),
            "created_at": order.created_at,
            "updated_at": order.updated_at
        }
        order_responses.append(OrderResponse(**order_dict))
    
    return OrderListResponse(
        orders=order_responses,
        total=total,
        page=page,
        per_page=per_page,
        pages=(total + per_page - 1) // per_page
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Create a new order."""
    # Get user
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Użytkownik nie znaleziony"
        )
    
    # AI analysis
    ai_analysis = await ai_service.analyze_order(
        title=order_data.title,
        description=order_data.description,
        db=db
    )
    
    # Generate reference number
    def generate_reference_number():
        prefix = "ZLC"
        timestamp = datetime.utcnow().strftime("%y%m%d")
        random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
        return f"{prefix}-{timestamp}-{random_part}"
    
    reference_number = generate_reference_number()
    
    # Create order
    order = Order(
        reference_number=reference_number,
        client_id=user.id,
        title=order_data.title,
        description=order_data.description,
        requirements=order_data.requirements,
        category_id=order_data.category_id or ai_analysis.suggested_category_id,
        budget_min=order_data.budget_min,
        budget_max=order_data.budget_max,
        budget_type=order_data.budget_type,
        location_type=order_data.location_type,
        city=order_data.city,
        postal_code=order_data.postal_code,
        address=order_data.address,
        deadline=order_data.deadline,
        start_date=order_data.start_date,
        estimated_duration=order_data.estimated_duration,
        urgency=order_data.urgency,
        requires_business=order_data.requires_business,
        requires_verified=order_data.requires_verified,
        min_rating=order_data.min_rating,
        # AI-generated fields
        ai_summary=ai_analysis.summary,
        quality_score=ai_analysis.quality_score,
        ai_category_suggestion=ai_analysis.suggested_category_id,
        ai_price_suggestion=ai_analysis.price_estimate_max,
        # Status
        status=OrderStatus.DRAFT,
        expires_at=datetime.utcnow() + timedelta(days=settings.ORDER_EXPIRY_DAYS)
    )
    
    db.add(order)
    
    # Update user stats
    user.orders_created += 1
    
    await db.commit()
    await db.refresh(order)
    
    # Load relationships
    result = await db.execute(
        select(Order)
        .where(Order.id == order.id)
        .options(selectinload(Order.client), selectinload(Order.category))
    )
    order = result.scalar_one()
    
    return _order_to_response(order)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get order by ID."""
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.client), selectinload(Order.category))
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    # Increment views
    order.views_count += 1
    await db.commit()
    
    return _order_to_response(order)


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: UUID,
    order_data: OrderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Update an order (only by owner, only in draft/published status)."""
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.client), selectinload(Order.category))
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    if str(order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nie masz uprawnień do edycji tego zlecenia"
        )
    
    if order.status not in [OrderStatus.DRAFT, OrderStatus.PUBLISHED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nie można edytować zlecenia w tym statusie"
        )
    
    # Update fields
    update_data = order_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(order, field, value)
    
    # Re-analyze if content changed
    if "title" in update_data or "description" in update_data:
        ai_analysis = await ai_service.analyze_order(
            title=order.title,
            description=order.description,
            db=db
        )
        order.ai_summary = ai_analysis.summary
        order.quality_score = ai_analysis.quality_score
    
    await db.commit()
    await db.refresh(order)
    
    return _order_to_response(order)


@router.post("/{order_id}/publish", response_model=OrderResponse)
async def publish_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Publish a draft order."""
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.client), selectinload(Order.category))
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    if str(order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nie masz uprawnień do publikacji tego zlecenia"
        )
    
    if order.status != OrderStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tylko zlecenia w statusie 'szkic' mogą być opublikowane"
        )
    
    # Check quality score warning
    if order.quality_score < 50:
        # In production, might require confirmation or improvements
        pass
    
    order.status = OrderStatus.PUBLISHED
    order.published_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(order)
    
    return _order_to_response(order)


@router.post("/{order_id}/cancel", response_model=MessageResponse)
async def cancel_order(
    order_id: UUID,
    reason: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Cancel an order."""
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    if str(order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nie masz uprawnień do anulowania tego zlecenia"
        )
    
    if order.status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nie można anulować tego zlecenia"
        )
    
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = datetime.utcnow()
    order.cancellation_reason = reason
    
    await db.commit()
    
    return MessageResponse(message="Zlecenie zostało anulowane")


@router.get("/{order_id}/analyze", response_model=AIOrderAnalysis)
async def analyze_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: TokenData = Depends(get_current_user)
):
    """Get AI analysis for an order."""
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    return await ai_service.analyze_order(
        title=order.title,
        description=order.description,
        db=db
    )


def _order_to_response(order: Order) -> OrderResponse:
    """Convert Order model to OrderResponse."""
    return OrderResponse(
        id=order.id,
        reference_number=order.reference_number,
        title=order.title,
        description=order.description,
        requirements=order.requirements,
        ai_summary=order.ai_summary,
        quality_score=order.quality_score,
        category=CategoryResponse.model_validate(order.category) if order.category else None,
        budget_min=order.budget_min,
        budget_max=order.budget_max,
        budget_type=order.budget_type,
        currency=order.currency,
        location_type=order.location_type,
        city=order.city,
        deadline=order.deadline,
        start_date=order.start_date,
        estimated_duration=order.estimated_duration,
        urgency=order.urgency,
        status=order.status.value,
        published_at=order.published_at,
        expires_at=order.expires_at,
        requires_business=order.requires_business,
        requires_verified=order.requires_verified,
        views_count=order.views_count,
        offers_count=order.offers_count,
        client=UserPublicProfile(
            id=order.client.id,
            display_name=order.client.display_name or order.client.email.split("@")[0],
            avatar_url=order.client.avatar_url,
            bio=order.client.bio,
            user_type=order.client.user_type.value,
            verification_status=order.client.verification_status.value,
            company_name=order.client.company_name,
            company_city=order.client.company_city,
            rating_as_contractor=float(order.client.rating_as_contractor or 0),
            reviews_count=order.client.reviews_count,
            orders_completed=order.client.orders_completed,
            created_at=order.client.created_at
        ),
        created_at=order.created_at,
        updated_at=order.updated_at
    )
