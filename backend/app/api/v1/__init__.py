"""
Zlecenie.net - API v1 Router
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth, orders, offers, categories, users, escrow,
    websocket, monitoring, admin
)

api_router = APIRouter()

# Core API
api_router.include_router(auth.router)
api_router.include_router(orders.router)
api_router.include_router(offers.router)
api_router.include_router(categories.router)
api_router.include_router(users.router)
api_router.include_router(escrow.router)

# Real-time & Monitoring
api_router.include_router(websocket.router)
api_router.include_router(monitoring.router)

# Admin
api_router.include_router(admin.router)
