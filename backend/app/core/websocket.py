"""
Zlecenie.net - WebSocket Manager
================================

Real-time notifications using WebSocket connections.
Supports: new offers, messages, status updates, escrow events.
"""

import asyncio
import json
import logging
from typing import Dict, Set, Optional, Any
from datetime import datetime
from uuid import UUID

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class WSMessage(BaseModel):
    """WebSocket message format."""
    type: str  # notification, offer, message, order_update, escrow_event
    event: str  # new, update, delete
    data: Dict[str, Any]
    timestamp: str = None
    
    def __init__(self, **data):
        if not data.get('timestamp'):
            data['timestamp'] = datetime.utcnow().isoformat()
        super().__init__(**data)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time updates.
    
    Usage:
        manager = ConnectionManager()
        
        # In endpoint:
        await manager.connect(websocket, user_id)
        
        # To broadcast:
        await manager.send_to_user(user_id, WSMessage(...))
        await manager.broadcast_to_order(order_id, WSMessage(...))
    """
    
    def __init__(self):
        # user_id -> set of websockets (user can have multiple connections)
        self.user_connections: Dict[str, Set[WebSocket]] = {}
        
        # order_id -> set of user_ids (for order-specific broadcasts)
        self.order_subscribers: Dict[str, Set[str]] = {}
        
        # websocket -> user_id (reverse lookup)
        self.socket_to_user: Dict[WebSocket, str] = {}
        
        # Statistics
        self.stats = {
            "total_connections": 0,
            "messages_sent": 0,
            "errors": 0,
        }
    
    async def connect(self, websocket: WebSocket, user_id: str) -> bool:
        """Accept a new WebSocket connection."""
        try:
            await websocket.accept()
            
            # Add to user connections
            if user_id not in self.user_connections:
                self.user_connections[user_id] = set()
            self.user_connections[user_id].add(websocket)
            
            # Reverse lookup
            self.socket_to_user[websocket] = user_id
            
            self.stats["total_connections"] += 1
            logger.info(f"WebSocket connected: user={user_id}, total={len(self.socket_to_user)}")
            
            # Send welcome message
            await self._send_to_socket(websocket, WSMessage(
                type="system",
                event="connected",
                data={"message": "Connected to zlecenie.net real-time updates"}
            ))
            
            return True
            
        except Exception as e:
            logger.error(f"WebSocket connect error: {e}")
            self.stats["errors"] += 1
            return False
    
    def disconnect(self, websocket: WebSocket):
        """Handle WebSocket disconnection."""
        user_id = self.socket_to_user.get(websocket)
        
        if user_id:
            # Remove from user connections
            if user_id in self.user_connections:
                self.user_connections[user_id].discard(websocket)
                if not self.user_connections[user_id]:
                    del self.user_connections[user_id]
            
            # Remove from reverse lookup
            del self.socket_to_user[websocket]
            
            # Remove from order subscriptions
            for order_id in list(self.order_subscribers.keys()):
                self.order_subscribers[order_id].discard(user_id)
                if not self.order_subscribers[order_id]:
                    del self.order_subscribers[order_id]
            
            logger.info(f"WebSocket disconnected: user={user_id}")
    
    async def subscribe_to_order(self, user_id: str, order_id: str):
        """Subscribe user to order updates."""
        if order_id not in self.order_subscribers:
            self.order_subscribers[order_id] = set()
        self.order_subscribers[order_id].add(user_id)
        logger.debug(f"User {user_id} subscribed to order {order_id}")
    
    async def unsubscribe_from_order(self, user_id: str, order_id: str):
        """Unsubscribe user from order updates."""
        if order_id in self.order_subscribers:
            self.order_subscribers[order_id].discard(user_id)
    
    async def send_to_user(self, user_id: str, message: WSMessage) -> int:
        """Send message to all connections of a user."""
        sent = 0
        connections = self.user_connections.get(user_id, set())
        
        for websocket in list(connections):
            if await self._send_to_socket(websocket, message):
                sent += 1
        
        return sent
    
    async def broadcast_to_order(self, order_id: str, message: WSMessage, exclude_user: str = None) -> int:
        """Broadcast message to all users subscribed to an order."""
        sent = 0
        subscribers = self.order_subscribers.get(order_id, set())
        
        for user_id in subscribers:
            if user_id != exclude_user:
                sent += await self.send_to_user(user_id, message)
        
        return sent
    
    async def broadcast_to_all(self, message: WSMessage) -> int:
        """Broadcast message to all connected users."""
        sent = 0
        
        for user_id in list(self.user_connections.keys()):
            sent += await self.send_to_user(user_id, message)
        
        return sent
    
    async def _send_to_socket(self, websocket: WebSocket, message: WSMessage) -> bool:
        """Send message to a specific WebSocket."""
        try:
            await websocket.send_json(message.model_dump())
            self.stats["messages_sent"] += 1
            return True
        except Exception as e:
            logger.warning(f"Failed to send to socket: {e}")
            self.stats["errors"] += 1
            # Connection might be dead, remove it
            self.disconnect(websocket)
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        return {
            **self.stats,
            "active_connections": len(self.socket_to_user),
            "unique_users": len(self.user_connections),
            "order_subscriptions": len(self.order_subscribers),
        }


# Global connection manager instance
ws_manager = ConnectionManager()


# ============================================
# Event Helpers
# ============================================

async def notify_new_offer(
    client_id: str,
    order_id: str,
    offer_data: Dict[str, Any]
):
    """Notify client about new offer on their order."""
    message = WSMessage(
        type="offer",
        event="new",
        data={
            "order_id": order_id,
            "offer": offer_data,
        }
    )
    await ws_manager.send_to_user(client_id, message)
    await ws_manager.broadcast_to_order(order_id, message, exclude_user=offer_data.get("contractor_id"))


async def notify_offer_accepted(
    contractor_id: str,
    order_id: str,
    offer_id: str
):
    """Notify contractor that their offer was accepted."""
    message = WSMessage(
        type="offer",
        event="accepted",
        data={
            "order_id": order_id,
            "offer_id": offer_id,
            "message": "Twoja oferta została zaakceptowana!"
        }
    )
    await ws_manager.send_to_user(contractor_id, message)


async def notify_new_message(
    recipient_id: str,
    order_id: str,
    message_data: Dict[str, Any]
):
    """Notify user about new message."""
    message = WSMessage(
        type="message",
        event="new",
        data={
            "order_id": order_id,
            "message": message_data,
        }
    )
    await ws_manager.send_to_user(recipient_id, message)


async def notify_order_update(
    order_id: str,
    update_type: str,
    data: Dict[str, Any]
):
    """Broadcast order update to all subscribers."""
    message = WSMessage(
        type="order_update",
        event=update_type,
        data={
            "order_id": order_id,
            **data,
        }
    )
    await ws_manager.broadcast_to_order(order_id, message)


async def notify_escrow_event(
    user_id: str,
    order_id: str,
    event_type: str,
    data: Dict[str, Any]
):
    """Notify user about escrow event (funded, released, refunded)."""
    message = WSMessage(
        type="escrow_event",
        event=event_type,
        data={
            "order_id": order_id,
            **data,
        }
    )
    await ws_manager.send_to_user(user_id, message)


async def notify_milestone_update(
    client_id: str,
    contractor_id: str,
    order_id: str,
    milestone_data: Dict[str, Any],
    event_type: str  # submitted, approved, revision_requested
):
    """Notify both parties about milestone update."""
    message = WSMessage(
        type="milestone",
        event=event_type,
        data={
            "order_id": order_id,
            "milestone": milestone_data,
        }
    )
    await ws_manager.send_to_user(client_id, message)
    await ws_manager.send_to_user(contractor_id, message)
