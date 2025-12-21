"""
Zlecenie.net - Escrow Service
Handles secure payment escrow for orders.
"""
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import stripe

from app.core.config import settings
from app.models import Order, Milestone, User
from app.models.order import EscrowStatus
from app.models.offer import MilestoneStatus

# Initialize Stripe
if settings.STRIPE_SECRET_KEY:
    stripe.api_key = settings.STRIPE_SECRET_KEY


class EscrowTransaction:
    """Represents an escrow transaction."""
    def __init__(
        self,
        id: UUID,
        order_id: UUID,
        milestone_id: Optional[UUID],
        payer_id: UUID,
        payee_id: UUID,
        amount: Decimal,
        platform_fee: Decimal,
        status: str,
        payment_intent_id: Optional[str] = None
    ):
        self.id = id
        self.order_id = order_id
        self.milestone_id = milestone_id
        self.payer_id = payer_id
        self.payee_id = payee_id
        self.amount = amount
        self.platform_fee = platform_fee
        self.status = status
        self.payment_intent_id = payment_intent_id


class EscrowService:
    """Service for managing escrow payments."""
    
    def __init__(self):
        self.stripe_enabled = bool(settings.STRIPE_SECRET_KEY)
    
    async def create_payment_intent(
        self,
        order: Order,
        amount: Decimal,
        payer: User,
        db: AsyncSession
    ) -> dict:
        """
        Create a Stripe payment intent for funding escrow.
        Returns client secret for frontend.
        """
        if not self.stripe_enabled:
            return {"error": "Płatności są tymczasowo niedostępne"}
        
        # Calculate platform fee
        platform_fee = amount * Decimal(str(payer.get_commission_rate()))
        
        try:
            # Create Stripe PaymentIntent
            intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Stripe uses cents
                currency="pln",
                metadata={
                    "order_id": str(order.id),
                    "order_reference": order.reference_number,
                    "payer_id": str(payer.id),
                    "platform_fee": str(platform_fee)
                },
                description=f"Zlecenie {order.reference_number}: {order.title[:100]}",
                # Transfer to platform account, we'll transfer to contractor on release
                # This requires Stripe Connect setup
            )
            
            # Update order escrow status
            order.escrow_status = EscrowStatus.PENDING
            order.escrow_amount = amount
            await db.commit()
            
            return {
                "client_secret": intent.client_secret,
                "payment_intent_id": intent.id,
                "amount": float(amount),
                "platform_fee": float(platform_fee),
                "total": float(amount)
            }
            
        except stripe.error.StripeError as e:
            return {"error": str(e)}
    
    async def confirm_payment(
        self,
        payment_intent_id: str,
        order_id: UUID,
        db: AsyncSession
    ) -> bool:
        """
        Confirm that payment was successful and update escrow status.
        Called by Stripe webhook or after successful payment.
        """
        try:
            # Verify with Stripe
            if self.stripe_enabled:
                intent = stripe.PaymentIntent.retrieve(payment_intent_id)
                if intent.status != "succeeded":
                    return False
            
            # Update order
            result = await db.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalar_one_or_none()
            
            if order:
                order.escrow_status = EscrowStatus.FUNDED
                await db.commit()
                return True
            
            return False
            
        except Exception as e:
            print(f"Payment confirmation error: {e}")
            return False
    
    async def release_milestone(
        self,
        milestone: Milestone,
        approved_by: User,
        db: AsyncSession
    ) -> dict:
        """
        Release escrow funds for a completed milestone.
        """
        if milestone.escrow_released:
            return {"error": "Środki już zostały wypłacone"}
        
        if milestone.status != MilestoneStatus.APPROVED:
            return {"error": "Etap musi być najpierw zatwierdzony"}
        
        # Get order and contractor
        result = await db.execute(
            select(Order).where(Order.id == milestone.order_id)
        )
        order = result.scalar_one_or_none()
        
        if not order or not order.contractor_id:
            return {"error": "Nie znaleziono zlecenia lub wykonawcy"}
        
        # Get contractor for commission calculation
        result = await db.execute(
            select(User).where(User.id == order.contractor_id)
        )
        contractor = result.scalar_one_or_none()
        
        if not contractor:
            return {"error": "Nie znaleziono wykonawcy"}
        
        # Calculate payout
        amount = milestone.amount
        platform_fee = amount * Decimal(str(contractor.get_commission_rate()))
        payout_amount = amount - platform_fee
        
        try:
            if self.stripe_enabled:
                # In production, this would transfer to contractor's connected account
                # stripe.Transfer.create(...)
                pass
            
            # Update milestone
            milestone.escrow_released = True
            milestone.released_at = datetime.utcnow()
            milestone.approved_at = datetime.utcnow()
            milestone.approved_by = approved_by.id
            
            # Update contractor earnings
            contractor.total_earned += payout_amount
            
            # Check if all milestones are released
            result = await db.execute(
                select(Milestone).where(
                    Milestone.contract_id == milestone.contract_id,
                    Milestone.escrow_released == False
                )
            )
            remaining = result.scalars().all()
            
            if not remaining:
                order.escrow_status = EscrowStatus.RELEASED
            else:
                order.escrow_status = EscrowStatus.PARTIAL_RELEASE
            
            await db.commit()
            
            return {
                "success": True,
                "amount_released": float(amount),
                "platform_fee": float(platform_fee),
                "payout_amount": float(payout_amount)
            }
            
        except Exception as e:
            await db.rollback()
            return {"error": str(e)}
    
    async def request_refund(
        self,
        order: Order,
        reason: str,
        requested_by: User,
        db: AsyncSession
    ) -> dict:
        """
        Request refund of escrow funds.
        This initiates a dispute if contractor disagrees.
        """
        if order.escrow_status not in [EscrowStatus.FUNDED, EscrowStatus.PARTIAL_RELEASE]:
            return {"error": "Brak środków do zwrotu"}
        
        # In production, this would create a dispute record
        # and notify both parties
        
        order.escrow_status = EscrowStatus.DISPUTED
        await db.commit()
        
        return {
            "success": True,
            "message": "Wniosek o zwrot został złożony. Wykonawca ma 72h na odpowiedź."
        }
    
    async def process_refund(
        self,
        order: Order,
        amount: Decimal,
        db: AsyncSession
    ) -> dict:
        """
        Process approved refund.
        """
        try:
            if self.stripe_enabled:
                # In production, this would refund via Stripe
                # stripe.Refund.create(...)
                pass
            
            order.escrow_status = EscrowStatus.REFUNDED
            
            # Update client stats
            result = await db.execute(
                select(User).where(User.id == order.client_id)
            )
            client = result.scalar_one_or_none()
            if client:
                # Refund doesn't count as spent
                pass
            
            await db.commit()
            
            return {
                "success": True,
                "amount_refunded": float(amount)
            }
            
        except Exception as e:
            await db.rollback()
            return {"error": str(e)}
    
    async def get_reservation_amount(self, order_price: Decimal) -> Decimal:
        """
        Calculate reservation fee (10% of order price).
        This is non-refundable if client cancels after accepting offer.
        """
        return order_price * Decimal(str(settings.RESERVATION_FEE_PERCENT))


# Singleton instance
escrow_service = EscrowService()
