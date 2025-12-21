"""
Zlecenie.net - Order background tasks
"""
from datetime import datetime, timedelta
from celery import shared_task
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.database import AsyncSessionLocal
from app.models import Order, OrderStatus, Category
import asyncio


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(name="app.tasks.order_tasks.expire_old_orders")
def expire_old_orders():
    """Mark expired orders as expired."""
    async def _expire():
        async with AsyncSessionLocal() as db:
            now = datetime.utcnow()
            result = await db.execute(
                update(Order)
                .where(
                    Order.status.in_([OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS]),
                    Order.expires_at < now
                )
                .values(status=OrderStatus.EXPIRED)
                .returning(Order.id)
            )
            expired_ids = result.scalars().all()
            await db.commit()
            return len(expired_ids)
    
    count = run_async(_expire())
    return f"Expired {count} orders"


@shared_task(name="app.tasks.order_tasks.send_expiry_reminders")
def send_expiry_reminders():
    """Send reminder emails for orders expiring in 3 days."""
    async def _send_reminders():
        async with AsyncSessionLocal() as db:
            # Find orders expiring in 3 days
            three_days = datetime.utcnow() + timedelta(days=3)
            four_days = datetime.utcnow() + timedelta(days=4)
            
            result = await db.execute(
                select(Order).where(
                    Order.status.in_([OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS]),
                    Order.expires_at.between(three_days, four_days)
                )
            )
            orders = result.scalars().all()
            
            # In production, send emails here
            for order in orders:
                # send_email(order.client.email, "Order expiring", ...)
                pass
            
            return len(orders)
    
    count = run_async(_send_reminders())
    return f"Sent {count} expiry reminders"


@shared_task(name="app.tasks.order_tasks.update_category_stats")
def update_category_stats():
    """Update category statistics."""
    async def _update_stats():
        async with AsyncSessionLocal() as db:
            # Get active orders count per category
            from sqlalchemy import func
            
            result = await db.execute(
                select(
                    Order.category_id,
                    func.count(Order.id).label("active_count"),
                    func.avg(Order.budget_max).label("avg_price")
                )
                .where(Order.status.in_([OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS]))
                .group_by(Order.category_id)
            )
            stats = result.all()
            
            for stat in stats:
                if stat.category_id:
                    await db.execute(
                        update(Category)
                        .where(Category.id == stat.category_id)
                        .values(
                            active_orders=stat.active_count,
                            avg_price=stat.avg_price
                        )
                    )
            
            await db.commit()
            return len(stats)
    
    count = run_async(_update_stats())
    return f"Updated {count} category stats"


@shared_task(name="app.tasks.order_tasks.notify_new_offer")
def notify_new_offer(order_id: str, offer_id: str):
    """Notify client about new offer."""
    async def _notify():
        async with AsyncSessionLocal() as db:
            from app.models import Offer
            
            result = await db.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalar_one_or_none()
            
            if order:
                # In production, send email/push notification
                # send_email(order.client.email, "New offer received", ...)
                pass
            
            return True
    
    run_async(_notify())
    return f"Notified about offer {offer_id}"
