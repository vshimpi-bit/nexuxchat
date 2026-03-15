"""
WebSocket connection manager and message broadcasting.
Supports per-room connections with Redis Pub/Sub for horizontal scaling.
"""
import json
from collections import defaultdict
from fastapi import WebSocket
from cache import (
    pubsub_manager, add_user_to_room_online, remove_user_from_room_online,
    set_user_status
)


class ConnectionManager:
    def __init__(self):
        # room_id -> {user_id: WebSocket}
        self.rooms: dict[int, dict[int, WebSocket]] = defaultdict(dict)

    async def connect(self, websocket: WebSocket, room_id: int, user_id: int):
        await websocket.accept()
        self.rooms[room_id][user_id] = websocket
        await add_user_to_room_online(room_id, user_id)
        await set_user_status(user_id, "online")
        # Subscribe to Redis channel for this room (cross-server)
        channel = f"room:{room_id}"
        await pubsub_manager.subscribe(channel, self._make_room_broadcast(room_id))

    def disconnect(self, room_id: int, user_id: int):
        self.rooms[room_id].pop(user_id, None)

    async def disconnect_async(self, room_id: int, user_id: int):
        self.disconnect(room_id, user_id)
        await remove_user_from_room_online(room_id, user_id)

    async def send_personal(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_text(json.dumps(message))
        except Exception:
            pass

    async def broadcast_to_room(self, room_id: int, message: dict, exclude_user: int = None):
        """Broadcast locally and via Redis Pub/Sub for cross-server delivery."""
        connections = self.rooms.get(room_id, {})
        for uid, ws in list(connections.items()):
            if exclude_user and uid == exclude_user:
                continue
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                self.disconnect(room_id, uid)
        # Also publish to Redis so other server instances can forward it
        await pubsub_manager.publish(f"room:{room_id}", message)

    def _make_room_broadcast(self, room_id: int):
        async def _callback(message: dict):
            """Called when Redis Pub/Sub delivers a message from another server."""
            connections = self.rooms.get(room_id, {})
            sender_id = message.get("user_id")
            for uid, ws in list(connections.items()):
                # Avoid duplicating to sender on the same server
                if uid == sender_id:
                    continue
                try:
                    await ws.send_text(json.dumps(message))
                except Exception:
                    self.disconnect(room_id, uid)
        return _callback

    def get_room_user_ids(self, room_id: int) -> list[int]:
        return list(self.rooms.get(room_id, {}).keys())


manager = ConnectionManager()
