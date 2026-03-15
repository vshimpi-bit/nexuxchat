import json
import asyncio
from typing import Optional
import time

class LocalPubSub:
    """Manages simple in-memory Pub/Sub for local single-server message broadcasting."""
    def __init__(self):
        self._subscribers = {}

    async def publish(self, channel: str, message: dict):
        if channel in self._subscribers:
            for cb in self._subscribers[channel]:
                try:
                    await cb(message)
                except Exception:
                    pass

    async def subscribe(self, channel: str, callback):
        if channel not in self._subscribers:
            self._subscribers[channel] = []
        self._subscribers[channel].append(callback)

async def get_redis():
    pass

async def close_redis():
    pass

pubsub_manager = LocalPubSub()

# Simple dict stores
_user_status = {}
_room_online = {}
_typing = {}

async def set_user_status(user_id: int, status: str):
    _user_status[user_id] = status

async def get_user_status(user_id: int) -> str:
    return _user_status.get(user_id, "offline")

async def get_online_users_in_room(room_id: int) -> list[int]:
    return list(_room_online.get(room_id, set()))

async def add_user_to_room_online(room_id: int, user_id: int):
    _room_online.setdefault(room_id, set()).add(user_id)

async def remove_user_from_room_online(room_id: int, user_id: int):
    if room_id in _room_online and user_id in _room_online[room_id]:
        _room_online[room_id].remove(user_id)

async def set_typing(room_id: int, user_id: int, username: str):
    _typing.setdefault(room_id, {})[user_id] = (username, time.time() + 5)

async def get_typing_users(room_id: int) -> list[str]:
    now = time.time()
    if room_id not in _typing:
        return []
    
    active = []
    # Use list() to avoid dictionary changed size during iteration
    for uid, (uname, expiry) in list(_typing[room_id].items()):
        if now < expiry:
            active.append(uname)
        else:
            del _typing[room_id][uid]
    return active
