"""
WebSocket endpoint — manages client connections and broadcasts updates.
"""

import json
import asyncio
from typing import List
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.services.db_service import db_service

router = APIRouter()


class ConnectionManager:
    """
    Manages active WebSocket connections.
    Provides methods to connect, disconnect, and broadcast messages.
    """

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection and add to active list."""
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"🔗 WebSocket client connected. Active: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket from the active list."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"🔌 WebSocket client disconnected. Active: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Send a JSON message to all connected clients."""
        if not self.active_connections:
            return

        payload = json.dumps(message)
        # Send to all clients, remove dead connections
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(payload)
            except Exception:
                disconnected.append(connection)

        # Clean up dead connections
        for conn in disconnected:
            self.disconnect(conn)

    @property
    def client_count(self) -> int:
        return len(self.active_connections)


# Global connection manager instance
manager = ConnectionManager()


@router.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time sentiment updates.
    
    On connect: immediately sends the last 20 records.
    Then waits for messages (keeps connection alive).
    On disconnect: cleanly removes the client.
    """
    await manager.connect(websocket)

    try:
        # Send initial data — last 20 records
        recent = db_service.fetch_recent(n=20)
        kpis = db_service.fetch_kpis(minutes=5)
        trend = db_service.fetch_trend(interval="1min", minutes=30)

        initial_payload = {
            "type": "initial",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {
                "recent": recent,
                "kpis": kpis,
                "trend": trend,
            }
        }
        await websocket.send_text(json.dumps(initial_payload))

        # Keep connection alive — listen for any client messages
        while True:
            # Wait for client messages (ping/pong or custom messages)
            data = await websocket.receive_text()
            # Echo back a simple acknowledgment
            await websocket.send_text(json.dumps({
                "type": "ack",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }))

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"⚠️ WebSocket error: {e}")
        manager.disconnect(websocket)
