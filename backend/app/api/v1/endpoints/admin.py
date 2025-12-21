"""
Zlecenie.net - Admin API
========================

Admin-only endpoints for managing users, orders, and system settings.
Requires admin role authentication.
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, UserStatus, UserType, VerificationStatus
from app.models.order import Order, OrderStatus, Category
from app.models.offer import Offer, OfferStatus

router = APIRouter(prefix="/admin", tags=["admin"])


# ============================================
# Auth Dependency
# ============================================

async def require_admin(current_user: User = Depends(get_current_user)):
    """Require admin role for access."""
    # In a real app, check user.role == 'admin' or user.is_admin
    # For now, we'll use premium users as admins
    if current_user.user_type != UserType.PREMIUM:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


# ============================================
# Schemas
# ============================================

class DashboardStats(BaseModel):
    users_total: int
    users_today: int
    users_business: int
    users_verified: int
    
    orders_total: int
    orders_today: int
    orders_active: int
    orders_completed: int
    
    offers_total: int
    offers_pending: int
    
    revenue_total: float
    revenue_month: float
    
    top_categories: List[dict]


class UserAdminView(BaseModel):
    id: str
    email: str
    display_name: Optional[str]
    user_type: str
    status: str
    verification_status: str
    company_name: Optional[str]
    orders_created: int
    orders_completed: int
    created_at: datetime
    last_login_at: Optional[datetime]


class OrderAdminView(BaseModel):
    id: str
    reference_number: str
    title: str
    status: str
    client_email: str
    contractor_email: Optional[str]
    budget_max: Optional[float]
    final_price: Optional[float]
    quality_score: int
    offers_count: int
    created_at: datetime


class UserUpdateAdmin(BaseModel):
    status: Optional[UserStatus] = None
    user_type: Optional[UserType] = None
    verification_status: Optional[VerificationStatus] = None


# ============================================
# Dashboard
# ============================================

@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Get admin dashboard statistics."""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = today.replace(day=1)
    
    # User stats
    users_total = await db.scalar(select(func.count(User.id)))
    users_today = await db.scalar(
        select(func.count(User.id)).where(User.created_at >= today)
    )
    users_business = await db.scalar(
        select(func.count(User.id)).where(User.user_type == UserType.BUSINESS)
    )
    users_verified = await db.scalar(
        select(func.count(User.id)).where(User.verification_status == VerificationStatus.VERIFIED)
    )
    
    # Order stats
    orders_total = await db.scalar(select(func.count(Order.id)))
    orders_today = await db.scalar(
        select(func.count(Order.id)).where(Order.created_at >= today)
    )
    orders_active = await db.scalar(
        select(func.count(Order.id)).where(
            Order.status.in_([OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS, OrderStatus.IN_PROGRESS])
        )
    )
    orders_completed = await db.scalar(
        select(func.count(Order.id)).where(Order.status == OrderStatus.COMPLETED)
    )
    
    # Offer stats
    offers_total = await db.scalar(select(func.count(Offer.id)))
    offers_pending = await db.scalar(
        select(func.count(Offer.id)).where(Offer.status == OfferStatus.PENDING)
    )
    
    # Revenue (platform fees from completed orders)
    revenue_total = await db.scalar(
        select(func.coalesce(func.sum(Order.platform_fee), 0)).where(
            Order.status == OrderStatus.COMPLETED
        )
    ) or 0
    
    revenue_month = await db.scalar(
        select(func.coalesce(func.sum(Order.platform_fee), 0)).where(
            and_(
                Order.status == OrderStatus.COMPLETED,
                Order.completed_at >= month_start
            )
        )
    ) or 0
    
    # Top categories
    top_cats_result = await db.execute(
        select(
            Category.name,
            Category.slug,
            func.count(Order.id).label('orders_count')
        )
        .join(Order, Order.category_id == Category.id)
        .group_by(Category.id)
        .order_by(func.count(Order.id).desc())
        .limit(5)
    )
    top_categories = [
        {"name": row[0], "slug": row[1], "orders": row[2]}
        for row in top_cats_result.fetchall()
    ]
    
    return DashboardStats(
        users_total=users_total or 0,
        users_today=users_today or 0,
        users_business=users_business or 0,
        users_verified=users_verified or 0,
        orders_total=orders_total or 0,
        orders_today=orders_today or 0,
        orders_active=orders_active or 0,
        orders_completed=orders_completed or 0,
        offers_total=offers_total or 0,
        offers_pending=offers_pending or 0,
        revenue_total=float(revenue_total),
        revenue_month=float(revenue_month),
        top_categories=top_categories
    )


# ============================================
# Users Management
# ============================================

@router.get("/users", response_model=dict)
async def list_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    user_type: Optional[UserType] = None,
    status: Optional[UserStatus] = None,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """List users with filters (admin)."""
    query = select(User)
    
    # Filters
    conditions = []
    if search:
        conditions.append(
            or_(
                User.email.ilike(f"%{search}%"),
                User.display_name.ilike(f"%{search}%"),
                User.company_name.ilike(f"%{search}%")
            )
        )
    if user_type:
        conditions.append(User.user_type == user_type)
    if status:
        conditions.append(User.status == status)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    # Count total
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    
    # Paginate
    query = query.order_by(User.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    users = result.scalars().all()
    
    return {
        "users": [
            UserAdminView(
                id=str(u.id),
                email=u.email,
                display_name=u.display_name,
                user_type=u.user_type.value,
                status=u.status.value,
                verification_status=u.verification_status.value,
                company_name=u.company_name,
                orders_created=u.orders_created or 0,
                orders_completed=u.orders_completed or 0,
                created_at=u.created_at,
                last_login_at=u.last_login_at
            )
            for u in users
        ],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page
    }


@router.get("/users/{user_id}")
async def get_user_admin(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Get user details (admin)."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "id": str(user.id),
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "display_name": user.display_name,
        "user_type": user.user_type.value,
        "status": user.status.value,
        "verification_status": user.verification_status.value,
        "company_name": user.company_name,
        "nip": user.nip,
        "regon": user.regon,
        "rating_as_client": float(user.rating_as_client or 0),
        "rating_as_contractor": float(user.rating_as_contractor or 0),
        "orders_created": user.orders_created or 0,
        "orders_completed": user.orders_completed or 0,
        "total_earned": float(user.total_earned or 0),
        "total_spent": float(user.total_spent or 0),
        "created_at": user.created_at.isoformat(),
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }


@router.patch("/users/{user_id}")
async def update_user_admin(
    user_id: UUID,
    data: UserUpdateAdmin,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Update user (admin)."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if data.status is not None:
        user.status = data.status
    if data.user_type is not None:
        user.user_type = data.user_type
    if data.verification_status is not None:
        user.verification_status = data.verification_status
    
    await db.commit()
    
    return {"message": "User updated", "user_id": str(user_id)}


@router.post("/users/{user_id}/suspend")
async def suspend_user(
    user_id: UUID,
    reason: str = Query(...),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Suspend user account."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.status = UserStatus.SUSPENDED
    await db.commit()
    
    # TODO: Send notification email to user
    
    return {"message": "User suspended", "reason": reason}


@router.post("/users/{user_id}/activate")
async def activate_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Activate suspended user account."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.status = UserStatus.ACTIVE
    await db.commit()
    
    return {"message": "User activated"}


# ============================================
# Orders Management
# ============================================

@router.get("/orders", response_model=dict)
async def list_orders_admin(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    status: Optional[OrderStatus] = None,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """List orders with filters (admin)."""
    query = select(Order).join(User, Order.client_id == User.id)
    
    conditions = []
    if search:
        conditions.append(
            or_(
                Order.title.ilike(f"%{search}%"),
                Order.reference_number.ilike(f"%{search}%")
            )
        )
    if status:
        conditions.append(Order.status == status)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    
    query = query.order_by(Order.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    orders = result.scalars().all()
    
    # Get client emails
    order_data = []
    for o in orders:
        client = await db.get(User, o.client_id)
        contractor = await db.get(User, o.contractor_id) if o.contractor_id else None
        
        order_data.append(OrderAdminView(
            id=str(o.id),
            reference_number=o.reference_number,
            title=o.title,
            status=o.status.value,
            client_email=client.email if client else "unknown",
            contractor_email=contractor.email if contractor else None,
            budget_max=float(o.budget_max) if o.budget_max else None,
            final_price=float(o.final_price) if o.final_price else None,
            quality_score=o.quality_score or 0,
            offers_count=o.offers_count or 0,
            created_at=o.created_at
        ))
    
    return {
        "orders": order_data,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page
    }


@router.post("/orders/{order_id}/cancel")
async def admin_cancel_order(
    order_id: UUID,
    reason: str = Query(...),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Cancel order as admin."""
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = datetime.utcnow()
    order.cancellation_reason = f"[Admin] {reason}"
    
    await db.commit()
    
    return {"message": "Order cancelled", "order_id": str(order_id)}


# ============================================
# System
# ============================================

@router.get("/system/stats")
async def system_stats(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Get system statistics."""
    from app.core.websocket import ws_manager
    from app.api.v1.endpoints.monitoring import METRICS
    
    return {
        "websocket": ws_manager.get_stats(),
        "metrics": {
            "http_requests_total": METRICS.get("http_requests_total", 0),
            "orders_created_total": METRICS.get("orders_created_total", 0),
            "offers_created_total": METRICS.get("offers_created_total", 0),
            "payments_processed_total": METRICS.get("payments_processed_total", 0),
        }
    }
