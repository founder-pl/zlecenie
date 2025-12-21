"""
Zlecenie.net - Cleanup background tasks
"""
from datetime import datetime, timedelta
from celery import shared_task
from sqlalchemy import delete
import asyncio

from app.core.database import AsyncSessionLocal


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(name="app.tasks.cleanup_tasks.cleanup_old_sessions")
def cleanup_old_sessions():
    """Clean up old sessions from Redis."""
    # This would interact with Redis to clean old sessions
    # In production, implement Redis cleanup logic
    return "Session cleanup completed"


@shared_task(name="app.tasks.cleanup_tasks.cleanup_old_notifications")
def cleanup_old_notifications():
    """Delete old read notifications (older than 30 days)."""
    async def _cleanup():
        async with AsyncSessionLocal() as db:
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            
            # This would be the actual cleanup query
            # result = await db.execute(
            #     delete(Notification).where(
            #         Notification.read_at.isnot(None),
            #         Notification.read_at < thirty_days_ago
            #     )
            # )
            # await db.commit()
            # return result.rowcount
            return 0
    
    count = run_async(_cleanup())
    return f"Cleaned up {count} old notifications"


@shared_task(name="app.tasks.cleanup_tasks.cleanup_expired_uploads")
def cleanup_expired_uploads():
    """Delete expired temporary uploads."""
    import os
    from app.core.config import settings
    
    upload_dir = settings.UPLOAD_DIR
    temp_dir = os.path.join(upload_dir, "temp")
    
    if not os.path.exists(temp_dir):
        return "No temp directory"
    
    count = 0
    cutoff = datetime.utcnow() - timedelta(hours=24)
    
    for filename in os.listdir(temp_dir):
        filepath = os.path.join(temp_dir, filename)
        if os.path.isfile(filepath):
            mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
            if mtime < cutoff:
                os.remove(filepath)
                count += 1
    
    return f"Cleaned up {count} expired uploads"
