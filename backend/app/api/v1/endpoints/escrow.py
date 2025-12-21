"""
Zlecenie.net - Escrow Endpoints
"""
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user, TokenData
from app.models import Order, OrderStatus, User, Milestone
from app.models.order import EscrowStatus
from app.models.offer import MilestoneStatus
from app.schemas import (
    EscrowFundRequest, EscrowReleaseRequest, EscrowResponse, MessageResponse
)
from app.services import escrow_service

router = APIRouter(prefix="/escrow", tags=["Escrow"])


@router.post("/fund", response_model=dict)
async def fund_escrow(
    request: EscrowFundRequest,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create payment intent to fund escrow for an order.
    Returns Stripe client secret for frontend payment.
    """
    # Get order
    result = await db.execute(
        select(Order).where(Order.id == request.order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    # Only client can fund escrow
    if str(order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tylko zleceniodawca może wpłacić depozyt"
        )
    
    # Check order status
    if order.status not in [OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS, OrderStatus.IN_PROGRESS]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nie można wpłacić depozytu dla tego zlecenia"
        )
    
    # Check if already funded
    if order.escrow_status == EscrowStatus.FUNDED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Depozyt został już wpłacony"
        )
    
    # Get user
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one()
    
    # Create payment intent
    payment_result = await escrow_service.create_payment_intent(
        order=order,
        amount=request.amount,
        payer=user,
        db=db
    )
    
    if "error" in payment_result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=payment_result["error"]
        )
    
    return payment_result


@router.post("/confirm/{payment_intent_id}", response_model=MessageResponse)
async def confirm_escrow_payment(
    payment_intent_id: str,
    order_id: UUID,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Confirm escrow payment after successful Stripe payment.
    Usually called by webhook, but can be called manually.
    """
    success = await escrow_service.confirm_payment(
        payment_intent_id=payment_intent_id,
        order_id=order_id,
        db=db
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nie udało się potwierdzić płatności"
        )
    
    return MessageResponse(message="Depozyt został wpłacony")


@router.post("/release", response_model=dict)
async def release_milestone_funds(
    request: EscrowReleaseRequest,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Release escrow funds for a completed milestone.
    Only client can release funds.
    """
    # Get milestone
    result = await db.execute(
        select(Milestone).where(Milestone.id == request.milestone_id)
    )
    milestone = result.scalar_one_or_none()
    
    if not milestone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Etap nie znaleziony"
        )
    
    # Get order to verify ownership
    result = await db.execute(
        select(Order).where(Order.id == milestone.order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    # Only client can release
    if str(order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tylko zleceniodawca może zwolnić środki"
        )
    
    # Get current user for approval
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one()
    
    # Release funds
    release_result = await escrow_service.release_milestone(
        milestone=milestone,
        approved_by=user,
        db=db
    )
    
    if "error" in release_result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=release_result["error"]
        )
    
    return release_result


@router.post("/refund/{order_id}", response_model=dict)
async def request_refund(
    order_id: UUID,
    reason: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Request refund of escrow funds.
    This initiates a dispute if contractor disagrees.
    """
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
    
    # Only client can request refund
    if str(order.client_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tylko zleceniodawca może zażądać zwrotu"
        )
    
    # Get user
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalar_one()
    
    refund_result = await escrow_service.request_refund(
        order=order,
        reason=reason,
        requested_by=user,
        db=db
    )
    
    if "error" in refund_result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=refund_result["error"]
        )
    
    return refund_result


@router.get("/{order_id}/status")
async def get_escrow_status(
    order_id: UUID,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get escrow status for an order."""
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zlecenie nie znalezione"
        )
    
    # Only client or contractor can view escrow status
    if str(order.client_id) != current_user.user_id and str(order.contractor_id) != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak dostępu do informacji o depozycie"
        )
    
    # Get milestones with escrow info
    result = await db.execute(
        select(Milestone).where(Milestone.order_id == order_id).order_by(Milestone.sort_order)
    )
    milestones = result.scalars().all()
    
    total_funded = sum(m.amount for m in milestones if m.escrow_funded)
    total_released = sum(m.amount for m in milestones if m.escrow_released)
    total_pending = sum(m.amount for m in milestones if m.escrow_funded and not m.escrow_released)
    
    return {
        "order_id": str(order_id),
        "escrow_status": order.escrow_status.value if order.escrow_status else "none",
        "escrow_amount": float(order.escrow_amount) if order.escrow_amount else 0,
        "total_funded": float(total_funded),
        "total_released": float(total_released),
        "total_pending": float(total_pending),
        "milestones": [
            {
                "id": str(m.id),
                "title": m.title,
                "amount": float(m.amount),
                "status": m.status.value,
                "escrow_funded": m.escrow_funded,
                "escrow_released": m.escrow_released,
                "released_at": m.released_at.isoformat() if m.released_at else None
            }
            for m in milestones
        ]
    }


@router.post("/webhook/stripe", include_in_schema=False)
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle Stripe webhooks for payment events.
    """
    import stripe
    from app.core.config import settings
    
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=500, detail="Webhook not configured")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle events
    if event["type"] == "payment_intent.succeeded":
        payment_intent = event["data"]["object"]
        order_id = payment_intent["metadata"].get("order_id")
        
        if order_id:
            await escrow_service.confirm_payment(
                payment_intent_id=payment_intent["id"],
                order_id=UUID(order_id),
                db=db
            )
    
    elif event["type"] == "payment_intent.payment_failed":
        payment_intent = event["data"]["object"]
        # Log failure, notify user
        pass
    
    return {"status": "success"}
