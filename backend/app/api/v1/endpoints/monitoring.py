"""
Zlecenie.net - Health & Monitoring
==================================

Health checks, metrics, and monitoring endpoints.
"""

import time
import asyncio
import platform
from datetime import datetime
from typing import Dict, Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis

from app.core.database import get_db
from app.core.config import settings

router = APIRouter(tags=["monitoring"])

# Start time for uptime calculation
START_TIME = time.time()

# Simple in-memory metrics (use Prometheus for production)
METRICS = {
    "http_requests_total": 0,
    "http_requests_by_status": {},
    "http_request_duration_seconds": [],
    "active_websocket_connections": 0,
    "db_queries_total": 0,
    "cache_hits": 0,
    "cache_misses": 0,
    "orders_created_total": 0,
    "offers_created_total": 0,
    "payments_processed_total": 0,
}


def increment_metric(name: str, value: int = 1, labels: Dict[str, str] = None):
    """Increment a metric counter."""
    if labels:
        key = f"{name}_{labels}"
        METRICS.setdefault(key, 0)
        METRICS[key] += value
    else:
        METRICS[name] = METRICS.get(name, 0) + value


def record_histogram(name: str, value: float):
    """Record a histogram value."""
    if name not in METRICS:
        METRICS[name] = []
    METRICS[name].append(value)
    # Keep last 1000 values
    if len(METRICS[name]) > 1000:
        METRICS[name] = METRICS[name][-1000:]


@router.get("/health")
async def health_check():
    """
    Basic health check endpoint.
    Returns 200 if the service is running.
    """
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/health/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """
    Readiness check - verifies all dependencies are available.
    """
    checks = {
        "database": False,
        "redis": False,
    }
    errors = []
    
    # Check PostgreSQL
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as e:
        errors.append(f"Database: {str(e)}")
    
    # Check Redis
    try:
        r = redis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.close()
        checks["redis"] = True
    except Exception as e:
        errors.append(f"Redis: {str(e)}")
    
    all_healthy = all(checks.values())
    
    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": checks,
        "errors": errors if errors else None,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/health/live")
async def liveness_check():
    """
    Liveness check - verifies the process is alive and not deadlocked.
    """
    # Simple check - if we can respond, we're alive
    return {
        "status": "alive",
        "uptime_seconds": int(time.time() - START_TIME),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/health/detailed")
async def detailed_health(db: AsyncSession = Depends(get_db)):
    """
    Detailed health check with system information.
    """
    import psutil
    
    # Database stats
    db_stats = {}
    try:
        result = await db.execute(text("""
            SELECT 
                (SELECT count(*) FROM users) as users_count,
                (SELECT count(*) FROM orders) as orders_count,
                (SELECT count(*) FROM offers) as offers_count
        """))
        row = result.fetchone()
        db_stats = {
            "users": row[0] if row else 0,
            "orders": row[1] if row else 0,
            "offers": row[2] if row else 0,
        }
    except Exception as e:
        db_stats = {"error": str(e)}
    
    # System stats
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    return {
        "status": "healthy",
        "app": {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "python_version": platform.python_version(),
        },
        "system": {
            "hostname": platform.node(),
            "platform": platform.platform(),
            "cpu_count": psutil.cpu_count(),
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory": {
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "percent_used": memory.percent,
            },
            "disk": {
                "total_gb": round(disk.total / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "percent_used": disk.percent,
            },
        },
        "database": db_stats,
        "uptime": {
            "seconds": int(time.time() - START_TIME),
            "started_at": datetime.fromtimestamp(START_TIME).isoformat(),
        },
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/metrics")
async def prometheus_metrics(response: Response):
    """
    Prometheus metrics endpoint.
    Returns metrics in Prometheus text format.
    """
    lines = []
    
    # Uptime
    lines.append(f"# HELP zlecenie_uptime_seconds Time since application start")
    lines.append(f"# TYPE zlecenie_uptime_seconds gauge")
    lines.append(f"zlecenie_uptime_seconds {int(time.time() - START_TIME)}")
    
    # HTTP requests
    lines.append(f"# HELP zlecenie_http_requests_total Total HTTP requests")
    lines.append(f"# TYPE zlecenie_http_requests_total counter")
    lines.append(f'zlecenie_http_requests_total {METRICS.get("http_requests_total", 0)}')
    
    # WebSocket connections
    lines.append(f"# HELP zlecenie_websocket_connections Active WebSocket connections")
    lines.append(f"# TYPE zlecenie_websocket_connections gauge")
    lines.append(f'zlecenie_websocket_connections {METRICS.get("active_websocket_connections", 0)}')
    
    # Business metrics
    lines.append(f"# HELP zlecenie_orders_created_total Total orders created")
    lines.append(f"# TYPE zlecenie_orders_created_total counter")
    lines.append(f'zlecenie_orders_created_total {METRICS.get("orders_created_total", 0)}')
    
    lines.append(f"# HELP zlecenie_offers_created_total Total offers created")
    lines.append(f"# TYPE zlecenie_offers_created_total counter")
    lines.append(f'zlecenie_offers_created_total {METRICS.get("offers_created_total", 0)}')
    
    lines.append(f"# HELP zlecenie_payments_processed_total Total payments processed")
    lines.append(f"# TYPE zlecenie_payments_processed_total counter")
    lines.append(f'zlecenie_payments_processed_total {METRICS.get("payments_processed_total", 0)}')
    
    # Cache stats
    lines.append(f"# HELP zlecenie_cache_hits_total Cache hits")
    lines.append(f"# TYPE zlecenie_cache_hits_total counter")
    lines.append(f'zlecenie_cache_hits_total {METRICS.get("cache_hits", 0)}')
    
    lines.append(f"# HELP zlecenie_cache_misses_total Cache misses")
    lines.append(f"# TYPE zlecenie_cache_misses_total counter")
    lines.append(f'zlecenie_cache_misses_total {METRICS.get("cache_misses", 0)}')
    
    # Request duration histogram
    durations = METRICS.get("http_request_duration_seconds", [])
    if durations:
        avg_duration = sum(durations) / len(durations)
        lines.append(f"# HELP zlecenie_http_request_duration_seconds HTTP request duration")
        lines.append(f"# TYPE zlecenie_http_request_duration_seconds summary")
        lines.append(f'zlecenie_http_request_duration_seconds_sum {sum(durations):.4f}')
        lines.append(f'zlecenie_http_request_duration_seconds_count {len(durations)}')
    
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return "\n".join(lines) + "\n"


@router.get("/metrics/json")
async def json_metrics():
    """
    JSON metrics endpoint for dashboards.
    """
    durations = METRICS.get("http_request_duration_seconds", [])
    
    return {
        "uptime_seconds": int(time.time() - START_TIME),
        "http": {
            "requests_total": METRICS.get("http_requests_total", 0),
            "avg_duration_ms": (sum(durations) / len(durations) * 1000) if durations else 0,
        },
        "websocket": {
            "active_connections": METRICS.get("active_websocket_connections", 0),
        },
        "business": {
            "orders_created": METRICS.get("orders_created_total", 0),
            "offers_created": METRICS.get("offers_created_total", 0),
            "payments_processed": METRICS.get("payments_processed_total", 0),
        },
        "cache": {
            "hits": METRICS.get("cache_hits", 0),
            "misses": METRICS.get("cache_misses", 0),
            "hit_rate": (
                METRICS.get("cache_hits", 0) / 
                max(METRICS.get("cache_hits", 0) + METRICS.get("cache_misses", 0), 1)
            ),
        },
        "timestamp": datetime.utcnow().isoformat(),
    }
