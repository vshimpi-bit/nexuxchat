"""
Commands parser: processes messages starting with '/' and executes server-side actions.
Supported commands:
  /create-room <name>        - Create a new room (admin/moderator)
  /join <room_name>          - Join a room
  /leave                     - Leave current room
  /kick <username>           - Kick a user (admin/moderator)
  /ban <username>            - Ban a user (admin)
  /unban <username>          - Unban a user (admin)
  /status <online|away>      - Set own status
  /users                     - List users in the room
  /dm <username> <message>   - Send a direct message
"""
from typing import Optional
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from models import User, Room, RoomMember, UserRole
from cache import set_user_status


class CommandResult:
    def __init__(self, success: bool, message: str, data: dict = None, broadcast: bool = False):
        self.success = success
        self.message = message
        self.data = data or {}
        self.broadcast = broadcast  # whether to broadcast to room


async def parse_and_execute(
    raw_text: str,
    current_user: User,
    room_id: int,
    db: AsyncSession
) -> Optional[CommandResult]:
    """Returns CommandResult if text is a command, else None."""
    if not raw_text.startswith("/"):
        return None

    parts = raw_text.strip().split()
    cmd = parts[0].lower()
    args = parts[1:]

    # ── /create-room <name> ──────────────────────────────────────────────────
    if cmd == "/create-room":
        if current_user.role not in (UserRole.admin, UserRole.moderator):
            return CommandResult(False, "Permission denied: admin or moderator required.")
        if not args:
            return CommandResult(False, "Usage: /create-room <room-name>")
        name = args[0].lower().lstrip("#")
        existing = await db.execute(select(Room).where(Room.name == name))
        if existing.scalar_one_or_none():
            return CommandResult(False, f"Room #{name} already exists.")
        room = Room(name=name, created_by=current_user.id)
        db.add(room)
        await db.flush()
        # Auto-join creator
        member = RoomMember(room_id=room.id, user_id=current_user.id)
        db.add(member)
        await db.commit()
        return CommandResult(True, f"Room #{name} created successfully.", {"room_id": room.id, "room_name": name})

    # ── /join <room_name> ────────────────────────────────────────────────────
    elif cmd == "/join":
        if not args:
            return CommandResult(False, "Usage: /join <room-name>")
        name = args[0].lower().lstrip("#")
        result = await db.execute(select(Room).where(Room.name == name))
        room = result.scalar_one_or_none()
        if not room:
            return CommandResult(False, f"Room #{name} not found.")
        existing = await db.execute(
            select(RoomMember).where(RoomMember.room_id == room.id, RoomMember.user_id == current_user.id)
        )
        if existing.scalar_one_or_none():
            return CommandResult(False, f"You are already a member of #{name}.")
        member = RoomMember(room_id=room.id, user_id=current_user.id)
        db.add(member)
        await db.commit()
        return CommandResult(True, f"Joined #{name}.", {"room_id": room.id, "room_name": name}, broadcast=True)

    # ── /leave ───────────────────────────────────────────────────────────────
    elif cmd == "/leave":
        await db.execute(
            delete(RoomMember).where(
                RoomMember.room_id == room_id,
                RoomMember.user_id == current_user.id
            )
        )
        await db.commit()
        return CommandResult(True, "You left the room.", {}, broadcast=True)

    # ── /kick <username> ─────────────────────────────────────────────────────
    elif cmd == "/kick":
        if current_user.role not in (UserRole.admin, UserRole.moderator):
            return CommandResult(False, "Permission denied: admin or moderator required.")
        if not args:
            return CommandResult(False, "Usage: /kick <username>")
        target_name = args[0]
        target = await db.execute(select(User).where(User.username == target_name))
        target_user = target.scalar_one_or_none()
        if not target_user:
            return CommandResult(False, f"User '{target_name}' not found.")
        if target_user.role == UserRole.admin and current_user.role != UserRole.admin:
            return CommandResult(False, "Cannot kick an admin.")
        await db.execute(
            delete(RoomMember).where(
                RoomMember.room_id == room_id,
                RoomMember.user_id == target_user.id
            )
        )
        await db.commit()
        return CommandResult(
            True, f"User '{target_name}' was kicked.",
            {"kicked_user_id": target_user.id, "kicked_username": target_name},
            broadcast=True
        )

    # ── /ban <username> ──────────────────────────────────────────────────────
    elif cmd == "/ban":
        if current_user.role != UserRole.admin:
            return CommandResult(False, "Permission denied: admin required.")
        if not args:
            return CommandResult(False, "Usage: /ban <username>")
        target_name = args[0]
        target = await db.execute(select(User).where(User.username == target_name))
        target_user = target.scalar_one_or_none()
        if not target_user:
            return CommandResult(False, f"User '{target_name}' not found.")
        if target_user.role == UserRole.admin:
            return CommandResult(False, "Cannot ban an admin.")
        target_user.is_banned = True
        await db.commit()
        return CommandResult(
            True, f"User '{target_name}' has been banned.",
            {"banned_user_id": target_user.id},
            broadcast=True
        )

    # ── /unban <username> ────────────────────────────────────────────────────
    elif cmd == "/unban":
        if current_user.role != UserRole.admin:
            return CommandResult(False, "Permission denied: admin required.")
        if not args:
            return CommandResult(False, "Usage: /unban <username>")
        target_name = args[0]
        target = await db.execute(select(User).where(User.username == target_name))
        target_user = target.scalar_one_or_none()
        if not target_user:
            return CommandResult(False, f"User '{target_name}' not found.")
        target_user.is_banned = False
        await db.commit()
        return CommandResult(True, f"User '{target_name}' has been unbanned.")

    # ── /status <online|away|offline> ────────────────────────────────────────
    elif cmd == "/status":
        if not args or args[0] not in ("online", "away", "offline"):
            return CommandResult(False, "Usage: /status <online|away|offline>")
        await set_user_status(current_user.id, args[0])
        return CommandResult(
            True, f"Status set to {args[0]}.",
            {"user_id": current_user.id, "status": args[0]},
            broadcast=True
        )

    # ── /users ────────────────────────────────────────────────────────────────
    elif cmd == "/users":
        result = await db.execute(
            select(User).join(RoomMember, RoomMember.user_id == User.id)
            .where(RoomMember.room_id == room_id)
        )
        users = result.scalars().all()
        user_list = [f"{u.username} ({u.role.value})" for u in users]
        return CommandResult(True, "Room members: " + ", ".join(user_list))

    else:
        return CommandResult(False, f"Unknown command: {cmd}. Type /help for list of commands.")
