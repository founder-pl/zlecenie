"""
Zlecenie.net - Verification background tasks
"""
from celery import shared_task
from sqlalchemy import select, update
import asyncio

from app.core.database import AsyncSessionLocal
from app.models import User, VerificationStatus
from app.services import verification_service


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(name="app.tasks.verification_tasks.verify_business")
def verify_business(user_id: str, nip: str):
    """Verify business by NIP using REGON API."""
    async def _verify():
        async with AsyncSessionLocal() as db:
            # Get user
            result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                return {"success": False, "error": "User not found"}
            
            # Verify NIP
            business_info = await verification_service.verify_by_nip(nip)
            
            if business_info and business_info.is_active:
                # Update user with verified data
                user.verification_status = VerificationStatus.VERIFIED
                user.company_name = business_info.company_name
                user.regon = business_info.regon
                user.krs = business_info.krs
                user.company_address = business_info.address
                user.company_city = business_info.city
                user.company_postal_code = business_info.postal_code
                
                await db.commit()
                
                return {
                    "success": True,
                    "company_name": business_info.company_name,
                    "city": business_info.city
                }
            else:
                user.verification_status = VerificationStatus.REJECTED
                await db.commit()
                
                return {
                    "success": False,
                    "error": "Business not found or inactive"
                }
    
    return run_async(_verify())


@shared_task(name="app.tasks.verification_tasks.recheck_verifications")
def recheck_verifications():
    """Periodically recheck business verifications."""
    async def _recheck():
        async with AsyncSessionLocal() as db:
            # Get all verified businesses
            result = await db.execute(
                select(User).where(
                    User.verification_status == VerificationStatus.VERIFIED,
                    User.nip.isnot(None)
                )
            )
            users = result.scalars().all()
            
            recheck_count = 0
            for user in users:
                business_info = await verification_service.verify_by_nip(user.nip)
                
                if not business_info or not business_info.is_active:
                    # Mark as needing re-verification
                    user.verification_status = VerificationStatus.PENDING
                    recheck_count += 1
            
            await db.commit()
            return recheck_count
    
    count = run_async(_recheck())
    return f"Rechecked verifications, {count} need re-verification"
