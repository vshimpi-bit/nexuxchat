from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel
from typing import Optional
from database import get_db
from models import Room, RoomMember, User, UserRole
from auth import get_current_user, require_role
import os
import aiofiles
from config import settings

router = APIRouter(prefix="/rooms", tags=["Rooms"])


class RoomCreate(BaseModel):
    name: str
    description: Optional[str] = None
    is_private: bool = False


class RoomResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_by: int
    is_private: bool
    created_at: str
    member_count: int = 0

    class Config:
        from_attributes = True


@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
async def create_room(
    body: RoomCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "moderator"))
):
    name = body.name.lower().lstrip("#").replace(" ", "-")
    existing = await db.execute(select(Room).where(Room.name == name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Room #{name} already exists.")

    room = Room(
        name=name,
        description=body.description,
        created_by=current_user.id,
        is_private=body.is_private
    )
    db.add(room)
    await db.flush()

    # Auto-add creator as member
    member = RoomMember(room_id=room.id, user_id=current_user.id)
    db.add(member)
    await db.commit()
    await db.refresh(room)

    return RoomResponse(
        id=room.id, name=room.name, description=room.description,
        created_by=room.created_by, is_private=room.is_private,
        created_at=room.created_at.isoformat(), member_count=1
    )


@router.get("", response_model=list[RoomResponse])
async def list_rooms(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Room))
    rooms = result.scalars().all()
    out = []
    for r in rooms:
        count_result = await db.execute(
            select(RoomMember).where(RoomMember.room_id == r.id)
        )
        count = len(count_result.scalars().all())
        out.append(RoomResponse(
            id=r.id, name=r.name, description=r.description,
            created_by=r.created_by, is_private=r.is_private,
            created_at=r.created_at.isoformat(), member_count=count
        ))
    return out


@router.post("/{room_id}/join", status_code=status.HTTP_200_OK)
async def join_room(
    room_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = await db.get(Room, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found.")

    existing = await db.execute(
        select(RoomMember).where(
            RoomMember.room_id == room_id,
            RoomMember.user_id == current_user.id
        )
    )
    if existing.scalar_one_or_none():
        return {"message": "Already a member."}

    db.add(RoomMember(room_id=room_id, user_id=current_user.id))
    await db.commit()
    return {"message": f"Joined #{room.name} successfully."}


@router.post("/{room_id}/leave", status_code=status.HTTP_200_OK)
async def leave_room(
    room_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    await db.execute(
        delete(RoomMember).where(
            RoomMember.room_id == room_id,
            RoomMember.user_id == current_user.id
        )
    )
    await db.commit()
    return {"message": "Left the room."}


@router.delete("/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_room(
    room_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    room = await db.get(Room, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found.")
    # Remove all members
    await db.execute(delete(RoomMember).where(RoomMember.room_id == room_id))
    await db.delete(room)
    await db.commit()


@router.get("/{room_id}/members")
async def get_room_members(
    room_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(User).join(RoomMember, RoomMember.user_id == User.id)
        .where(RoomMember.room_id == room_id)
    )
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "role": u.role.value,
            "avatar_url": u.avatar_url,
            "status": u.status.value,
        }
        for u in users
    ]


@router.get("/my", response_model=list[RoomResponse])
async def my_rooms(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(Room).join(RoomMember, RoomMember.room_id == Room.id)
        .where(RoomMember.user_id == current_user.id)
    )
    rooms = result.scalars().all()
    return [
        RoomResponse(
            id=r.id, name=r.name, description=r.description,
            created_by=r.created_by, is_private=r.is_private,
            created_at=r.created_at.isoformat()
        )
        for r in rooms
    ]
