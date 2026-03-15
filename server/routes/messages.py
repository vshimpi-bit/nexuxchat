import os
import uuid
import aiofiles
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import Optional
from database import get_db
from models import Message, RoomMember, Reaction, User
from auth import get_current_user
from config import settings

router = APIRouter(tags=["Messages"])


class MessageResponse(BaseModel):
    id: int
    room_id: int
    user_id: int
    username: str
    avatar_url: Optional[str]
    message_text: str
    timestamp: str
    parent_id: Optional[int]
    file_url: Optional[str]
    file_name: Optional[str]
    file_type: Optional[str]
    reactions: list[dict]

    class Config:
        from_attributes = True


async def _build_message_response(msg: Message, db: AsyncSession) -> MessageResponse:
    user = await db.get(User, msg.user_id)
    # Gather reactions
    reaction_result = await db.execute(
        select(Reaction).where(Reaction.message_id == msg.id)
    )
    reactions = reaction_result.scalars().all()
    reaction_map: dict[str, list] = {}
    for r in reactions:
        reaction_map.setdefault(r.emoji, []).append(r.user_id)

    return MessageResponse(
        id=msg.id,
        room_id=msg.room_id,
        user_id=msg.user_id,
        username=user.username if user else "unknown",
        avatar_url=user.avatar_url if user else None,
        message_text=msg.message_text,
        timestamp=msg.timestamp.isoformat(),
        parent_id=msg.parent_id,
        file_url=msg.file_url,
        file_name=msg.file_name,
        file_type=msg.file_type,
        reactions=[{"emoji": k, "user_ids": v, "count": len(v)} for k, v in reaction_map.items()],
    )


@router.get("/rooms/{room_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    room_id: int,
    limit: int = Query(50, le=200),
    before_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify membership
    membership = await db.execute(
        select(RoomMember).where(
            RoomMember.room_id == room_id,
            RoomMember.user_id == current_user.id
        )
    )
    if not membership.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not a member of this room.")

    query = select(Message).where(
        Message.room_id == room_id,
        Message.is_deleted == False
    ).order_by(desc(Message.timestamp)).limit(limit)

    if before_id:
        query = query.where(Message.id < before_id)

    result = await db.execute(query)
    messages = result.scalars().all()
    messages = list(reversed(messages))  # chronological order

    return [await _build_message_response(m, db) for m in messages]


@router.get("/rooms/{room_id}/messages/{message_id}/replies", response_model=list[MessageResponse])
async def get_thread_replies(
    room_id: int,
    message_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    membership = await db.execute(
        select(RoomMember).where(
            RoomMember.room_id == room_id,
            RoomMember.user_id == current_user.id
        )
    )
    if not membership.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not a member of this room.")

    result = await db.execute(
        select(Message)
        .where(Message.parent_id == message_id, Message.is_deleted == False)
        .order_by(Message.timestamp)
    )
    messages = result.scalars().all()
    return [await _build_message_response(m, db) for m in messages]


@router.delete("/messages/{message_id}", status_code=204)
async def delete_message(
    message_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    msg = await db.get(Message, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found.")
    if msg.user_id != current_user.id and current_user.role.value not in ("admin", "moderator"):
        raise HTTPException(status_code=403, detail="Cannot delete another user's message.")
    msg.is_deleted = True
    await db.commit()


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    if file.size and file.size > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 10MB).")

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(exist_ok=True)

    ext = Path(file.filename).suffix
    unique_name = f"{uuid.uuid4()}{ext}"
    save_path = upload_dir / unique_name

    async with aiofiles.open(save_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    return {
        "file_url": f"/uploads/{unique_name}",
        "file_name": file.filename,
        "file_type": file.content_type,
    }


@router.get("/notifications")
async def get_notifications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from models import Notification
    result = await db.execute(
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(50)
    )
    notifs = result.scalars().all()
    return [
        {
            "id": n.id, "message": n.message, "type": n.type,
            "is_read": n.is_read, "created_at": n.created_at.isoformat()
        }
        for n in notifs
    ]


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from models import Notification
    notif = await db.get(Notification, notification_id)
    if not notif or notif.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    await db.commit()
    return {"message": "Marked as read."}


@router.get("/users/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "role": current_user.role.value,
        "status": current_user.status.value,
        "avatar_url": current_user.avatar_url,
        "created_at": current_user.created_at.isoformat(),
    }
