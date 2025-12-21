"""
Zlecenie.net - WebSocket Endpoint
=================================

WebSocket endpoint for real-time notifications.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
import json
import logging

from app.core.database import get_db
from app.core.security import decode_token
from app.core.websocket import ws_manager, WSMessage

logger = logging.getLogger(__name__)

router = APIRouter()


async def get_user_from_token(token: str) -> str | None:
    """Validate token and return user_id."""
    try:
        payload = decode_token(token)
        return payload.get("sub")  # user_id
    except Exception as e:
        logger.warning(f"Invalid WebSocket token: {e}")
        return None


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token"),
):
    """
    WebSocket endpoint for real-time updates.
    
    Connect with: ws://localhost:8000/api/v1/ws?token=<access_token>
    
    Messages received from client:
    - {"action": "subscribe", "order_id": "..."}
    - {"action": "unsubscribe", "order_id": "..."}
    - {"action": "ping"}
    
    Messages sent to client:
    - {"type": "notification|offer|message|order_update|escrow_event", "event": "...", "data": {...}}
    """
    # Authenticate
    user_id = await get_user_from_token(token)
    if not user_id:
        await websocket.close(code=4001, reason="Invalid token")
        return
    
    # Connect
    connected = await ws_manager.connect(websocket, user_id)
    if not connected:
        return
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                action = message.get("action")
                
                if action == "subscribe" and message.get("order_id"):
                    await ws_manager.subscribe_to_order(user_id, message["order_id"])
                    await websocket.send_json({
                        "type": "system",
                        "event": "subscribed",
                        "data": {"order_id": message["order_id"]}
                    })
                
                elif action == "unsubscribe" and message.get("order_id"):
                    await ws_manager.unsubscribe_from_order(user_id, message["order_id"])
                    await websocket.send_json({
                        "type": "system",
                        "event": "unsubscribed",
                        "data": {"order_id": message["order_id"]}
                    })
                
                elif action == "ping":
                    await websocket.send_json({
                        "type": "system",
                        "event": "pong",
                        "data": {}
                    })
                
                else:
                    await websocket.send_json({
                        "type": "error",
                        "event": "unknown_action",
                        "data": {"message": f"Unknown action: {action}"}
                    })
                    
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "event": "invalid_json",
                    "data": {"message": "Invalid JSON format"}
                })
                
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        ws_manager.disconnect(websocket)


@router.get("/ws/stats")
async def websocket_stats():
    """Get WebSocket connection statistics (admin only)."""
    return ws_manager.get_stats()
