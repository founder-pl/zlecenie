"""
Zlecenie.net - Celery Configuration
Background task processing for emails, notifications, etc.
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "zlecenie",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.email_tasks",
        "app.tasks.order_tasks",
        "app.tasks.verification_tasks"
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Warsaw",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Scheduled tasks
celery_app.conf.beat_schedule = {
    # Expire old orders every hour
    "expire-old-orders": {
        "task": "app.tasks.order_tasks.expire_old_orders",
        "schedule": crontab(minute=0),
    },
    # Send reminder emails for expiring orders
    "send-expiry-reminders": {
        "task": "app.tasks.order_tasks.send_expiry_reminders",
        "schedule": crontab(hour=9, minute=0),
    },
    # Clean up old sessions
    "cleanup-sessions": {
        "task": "app.tasks.cleanup_tasks.cleanup_old_sessions",
        "schedule": crontab(hour=3, minute=0),
    },
    # Update category statistics
    "update-category-stats": {
        "task": "app.tasks.order_tasks.update_category_stats",
        "schedule": crontab(minute=30),
    },
}
