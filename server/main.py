"""
NexusChat — Real-Time Internal Messaging Platform
FastAPI + SQLAlchemy (async) + Redis + WebSockets
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from database import create_tables
from cache import get_redis, close_redis
from routes.users import router as auth_router
from routes.rooms import router as rooms_router
from routes.messages import router as messages_router
from websocket import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await create_tables()
    await get_redis()          # warm up redis connection
    # Seed default rooms
    await seed_default_rooms()
    yield
    # Shutdown
    await close_redis()


app = FastAPI(
    title="NexusChat API",
    description="Real-Time Internal Messaging Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file serving for uploads
uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Routers
app.include_router(auth_router)
app.include_router(rooms_router)
app.include_router(messages_router)
app.include_router(ws_router)


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "NexusChat"}


async def seed_default_rooms():
    """Ensure default rooms exist on first boot."""
    from database import AsyncSessionLocal
    from models import Room, User, RoomMember, UserRole
    from sqlalchemy import select
    from auth import hash_password

    async with AsyncSessionLocal() as db:
        # Create system admin if none exists
        admin_result = await db.execute(
            select(User).where(User.role == UserRole.admin)
        )
        admin = admin_result.scalar_one_or_none()

        if not admin:
            admin = User(
                username="admin",
                email="admin@nexuschat.local",
                password_hash=hash_password("Admin@123"),
                role=UserRole.admin,
            )
            db.add(admin)
            await db.flush()

        # Seed default channels
        default_rooms = ["general", "engineering", "design", "announcements", "random"]
        for room_name in default_rooms:
            existing = await db.execute(select(Room).where(Room.name == room_name))
            if not existing.scalar_one_or_none():
                room = Room(name=room_name, created_by=admin.id, description=f"# {room_name.capitalize()}")
                db.add(room)
                await db.flush()
                db.add(RoomMember(room_id=room.id, user_id=admin.id))

        await db.commit()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
