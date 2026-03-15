"""
WebSocket endpoint for real-time messaging.
Each connection is scoped to a single room.

URL: ws://host/ws/{room_id}?token=<jwt>

Client → Server events (JSON payload with "type" key):
  send_message : { type, message_text }
  typing       : { type }
  reaction     : { type, message_id, emoji }

Server → Client events:
  receive_message  - new chat message
  user_joined      - someone entered the room
  user_left        - someone left the room
  typing           - typing indicator
  command_result   - result of a / command
  reaction         - emoji reaction applied
  error            - error feedback
"""
import json
from datetime import datetime
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import select
from database import AsyncSessionLocal
from models import User, Room, RoomMember, Message, Reaction
from auth import get_current_user_ws
from websocket_manager import manager
from commands import parse_and_execute
from cache import set_typing, get_typing_users

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/{room_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: int,
    token: str = Query(...)
):
    async with AsyncSessionLocal() as db:
        # Authenticate
        user: User = await get_current_user_ws(token, db)
        if not user:
            await websocket.close(code=4001, reason="Unauthorized")
            return

        # Verify room exists and user is a member
        room_result = await db.execute(select(Room).where(Room.id == room_id))
        room = room_result.scalar_one_or_none()
        if not room:
            await websocket.close(code=4004, reason="Room not found")
            return

        membership = await db.execute(
            select(RoomMember).where(
                RoomMember.room_id == room_id,
                RoomMember.user_id == user.id
            )
        )
        if not membership.scalar_one_or_none():
            await websocket.close(code=4003, reason="Not a member of this room")
            return

        # Accept and register connection
        await manager.connect(websocket, room_id, user.id)

        # Notify others that user joined
        join_event = {
            "type": "user_joined",
            "user_id": user.id,
            "username": user.username,
            "avatar_url": user.avatar_url,
            "timestamp": datetime.utcnow().isoformat(),
        }
        await manager.broadcast_to_room(room_id, join_event, exclude_user=user.id)

        try:
            while True:
                raw = await websocket.receive_text()
                try:
                    payload = json.loads(raw)
                except json.JSONDecodeError:
                    await manager.send_personal({"type": "error", "message": "Invalid JSON"}, websocket)
                    continue

                event_type = payload.get("type")

                # ── TYPING INDICATOR ──────────────────────────────────────────
                if event_type == "typing":
                    await set_typing(room_id, user.id, user.username)
                    typing_users = await get_typing_users(room_id)
                    typing_event = {
                        "type": "typing",
                        "typing_users": [u for u in typing_users if u != user.username],
                        "room_id": room_id,
                    }
                    await manager.broadcast_to_room(room_id, typing_event, exclude_user=user.id)

                # ── REACTION ──────────────────────────────────────────────────
                elif event_type == "reaction":
                    message_id = payload.get("message_id")
                    emoji = payload.get("emoji", "")
                    if message_id and emoji:
                        async with AsyncSessionLocal() as inner_db:
                            reaction = Reaction(
                                message_id=message_id,
                                user_id=user.id,
                                emoji=emoji
                            )
                            inner_db.add(reaction)
                            await inner_db.commit()
                        reaction_event = {
                            "type": "reaction",
                            "message_id": message_id,
                            "user_id": user.id,
                            "username": user.username,
                            "emoji": emoji,
                            "timestamp": datetime.utcnow().isoformat(),
                        }
                        await manager.broadcast_to_room(room_id, reaction_event)

                # ── SEND MESSAGE ──────────────────────────────────────────────
                elif event_type == "send_message":
                    message_text = payload.get("message_text", "").strip()
                    parent_id = payload.get("parent_id")
                    file_url = payload.get("file_url")
                    file_name = payload.get("file_name")
                    file_type = payload.get("file_type")

                    if not message_text and not file_url:
                        continue

                    # Check for commands
                    if message_text.startswith("/"):
                        async with AsyncSessionLocal() as cmd_db:
                            cmd_user = await cmd_db.get(User, user.id)
                            result = await parse_and_execute(message_text, cmd_user, room_id, cmd_db)
                        if result:
                            cmd_event = {
                                "type": "command_result",
                                "success": result.success,
                                "message": result.message,
                                "data": result.data,
                                "timestamp": datetime.utcnow().isoformat(),
                            }
                            await manager.send_personal(cmd_event, websocket)
                            if result.broadcast and result.success:
                                await manager.broadcast_to_room(room_id, {
                                    "type": "system_message",
                                    "message": f"[{user.username}] {result.message}",
                                    "timestamp": datetime.utcnow().isoformat(),
                                }, exclude_user=user.id)
                        continue

                    # Regular message — persist and broadcast
                    async with AsyncSessionLocal() as msg_db:
                        msg = Message(
                            room_id=room_id,
                            user_id=user.id,
                            message_text=message_text,
                            parent_id=parent_id,
                            file_url=file_url,
                            file_name=file_name,
                            file_type=file_type,
                        )
                        msg_db.add(msg)
                        await msg_db.commit()
                        await msg_db.refresh(msg)
                        msg_id = msg.id
                        msg_ts = msg.timestamp.isoformat()

                    broadcast_event = {
                        "type": "receive_message",
                        "id": msg_id,
                        "room_id": room_id,
                        "user_id": user.id,
                        "username": user.username,
                        "avatar_url": user.avatar_url,
                        "message_text": message_text,
                        "parent_id": parent_id,
                        "file_url": file_url,
                        "file_name": file_name,
                        "file_type": file_type,
                        "timestamp": msg_ts,
                        "reactions": [],
                    }
                    await manager.broadcast_to_room(room_id, broadcast_event)

        except WebSocketDisconnect:
            await manager.disconnect_async(room_id, user.id)
            leave_event = {
                "type": "user_left",
                "user_id": user.id,
                "username": user.username,
                "timestamp": datetime.utcnow().isoformat(),
            }
            await manager.broadcast_to_room(room_id, leave_event)
