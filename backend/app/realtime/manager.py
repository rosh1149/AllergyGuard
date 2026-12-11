"""Authenticated WebSocket connection manager with room-based authorization.

Single-instance note:
  This in-memory ConnectionManager serves all clients connected to one FastAPI/Uvicorn
  worker process. Multi-worker deployments can swap `broadcast_event` to publish via
  PostgreSQL LISTEN/NOTIFY or Redis Pub/Sub without changing callers.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from fastapi import WebSocket

from app.models.community import DomainEvent

log = logging.getLogger(__name__)


@dataclass
class ClientConnection:
    websocket: WebSocket
    user_id: int
    role: str
    restaurant_ids: set[int] = field(default_factory=set)
    rooms: set[str] = field(default_factory=set)


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[WebSocket, ClientConnection] = {}
        self._lock = asyncio.Lock()

    async def connect(
        self,
        websocket: WebSocket,
        *,
        user_id: int,
        role: str,
        restaurant_ids: set[int],
    ) -> ClientConnection:
        await websocket.accept()
        rooms = {f"user:{user_id}"}
        if role == "admin":
            rooms.add("role:admin")
        for rid in restaurant_ids:
            rooms.add(f"restaurant:{rid}")
        conn = ClientConnection(
            websocket=websocket,
            user_id=user_id,
            role=role,
            restaurant_ids=set(restaurant_ids),
            rooms=rooms,
        )
        async with self._lock:
            self._connections[websocket] = conn
        return conn

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.pop(websocket, None)

    async def subscribe(self, websocket: WebSocket, room: str) -> bool:
        """Authorize and subscribe a connected client to a room."""
        async with self._lock:
            conn = self._connections.get(websocket)
            if conn is None:
                return False
            if room.startswith("public:"):
                conn.rooms.add(room)
                return True
            if room == f"user:{conn.user_id}":
                conn.rooms.add(room)
                return True
            if room == "role:admin" and conn.role == "admin":
                conn.rooms.add(room)
                return True
            if room.startswith("restaurant:"):
                try:
                    rid = int(room.split(":", 1)[1])
                except ValueError:
                    return False
                if conn.role == "admin" or rid in conn.restaurant_ids:
                    conn.rooms.add(room)
                    return True
            return False

    async def unsubscribe(self, websocket: WebSocket, room: str) -> None:
        async with self._lock:
            conn = self._connections.get(websocket)
            if conn is not None:
                conn.rooms.discard(room)

    async def broadcast_event(self, event: DomainEvent, target_rooms: set[str], target_user_ids: set[int] | None = None) -> None:
        """Broadcast a committed DomainEvent only to authorized rooms / target users."""
        rooms = set(target_rooms)
        if target_user_ids:
            for uid in target_user_ids:
                rooms.add(f"user:{uid}")
        message = {
            "event_id": event.event_id,
            "event_type": event.event_type,
            "restaurant_id": event.restaurant_id,
            "menu_item_id": event.menu_item_id,
            "report_id": event.report_id,
            "payload": event.payload,
            "created_at": event.created_at.isoformat() if event.created_at else None,
        }
        from app.core.redis_state import redis_publish

        redis_publish("ws:events", {"rooms": sorted(rooms), "message": message})
        async with self._lock:
            targets = [c.websocket for c in self._connections.values() if c.rooms & rooms]
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.pop(ws, None)


ws_manager = ConnectionManager()
