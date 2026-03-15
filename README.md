# NexusChat ⚡

> Real-Time Internal Messaging Platform — Discord/Teams-style, built with FastAPI + React

![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.11+-green)
![React](https://img.shields.io/badge/react-18-blue)

---

## 🏗 Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                           NexusChat                                   │
│                                                                        │
│   React Frontend (Vite)          FastAPI Backend                       │
│   ┌─────────────────┐            ┌────────────────────────────────┐   │
│   │  AuthPage        │  REST API  │  /auth/register  /auth/login   │   │
│   │  ChatLayout      │◄─────────►│  /rooms  /messages  /upload    │   │
│   │  Sidebar         │           │  /ws/{room_id}  (WebSocket)    │   │
│   │  MessageList     │  WebSocket │                                │   │
│   │  MembersPanel    │◄─────────►│  ConnectionManager             │   │
│   └─────────────────┘            │  Redis Pub/Sub (multi-server)  │   │
│                                  └──────────┬─────────────────────┘   │
│                                             │                          │
│                              ┌──────────────┼──────────────┐          │
│                              ▼              ▼              ▼           │
│                         PostgreSQL        Redis        File Storage    │
│                         (messages,      (cache,        (/uploads)      │
│                          users,         pub/sub,                       │
│                          rooms)         typing,                        │
│                                         presence)                      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **PostgreSQL** running locally
- **Redis** running locally

### 1. Database Setup (PostgreSQL)

```sql
CREATE DATABASE nexuschat;
```

### 2. Backend Setup

```bash
cd server
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt

# Edit .env with your PostgreSQL credentials
cp .env.example .env
```

Edit `server/.env`:
```env
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/nexuschat
REDIS_URL=redis://localhost:6379
SECRET_KEY=change-me-to-something-random-32+chars
```

```bash
# Start the backend (tables created automatically on first run)
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup

```bash
cd client
npm install
npm run dev
```

Open **http://localhost:3000**

### Default Admin Account

| Field    | Value                          |
|----------|-------------------------------|
| Email    | `admin@nexuschat.local`       |
| Password | `Admin@123`                   |
| Role     | `admin`                       |

---

## 🎯 Features

### Tier 1 — Core
| Feature | Description |
|---------|-------------|
| ✅ **Authentication** | Register / Login with JWT tokens |
| ✅ **Rooms / Channels** | Create, join, leave rooms (role-gated) |
| ✅ **Real-Time Messaging** | WebSocket-powered instant delivery |
| ✅ **Role-Based Permissions** | admin > moderator > member |
| ✅ **Slash Commands** | `/create-room`, `/join`, `/leave`, `/kick`, `/ban`, `/status`, `/users` |
| ✅ **Message History** | Paginated `GET /rooms/{id}/messages` |

### Tier 2 — Advanced
| Feature | Description |
|---------|-------------|
| ✅ **Typing Indicators** | "Varad is typing..." with animated dots |
| ✅ **Presence System** | online / away / offline with status dots |
| ✅ **Notifications** | Stored in DB, `/notifications` endpoint |
| ✅ **File Sharing** | Upload images/files, preview in chat |
| ✅ **Message Reactions** | 👍 ❤️ 🔥 and more, stored in DB |
| ✅ **Threaded Conversations** | Reply-to-message with parent_id |

### Tier 3 — Scalability
| Feature | Description |
|---------|-------------|
| ✅ **Redis Pub/Sub** | Cross-server WebSocket broadcasting |
| ✅ **Connection Pooling** | SQLAlchemy async pool (10 + 20 overflow) |
| ✅ **Auto-Reconnect** | Client-side WS reconnect on abnormal close |
| ✅ **Horizontal Scaling Ready** | Multiple FastAPI instances via Redis Pub/Sub |

---

## 📡 API Reference

### Authentication
```
POST /auth/register  →  { username, email, password }
POST /auth/login     →  { email, password }
```

### Rooms
```
POST   /rooms                  →  Create room (admin/mod)
GET    /rooms                  →  List all rooms
POST   /rooms/{id}/join        →  Join a room
POST   /rooms/{id}/leave       →  Leave a room
DELETE /rooms/{id}             →  Delete room (admin)
GET    /rooms/{id}/members     →  List members
GET    /rooms/my               →  My joined rooms
```

### Messages
```
GET    /rooms/{id}/messages          →  Paginated history
GET    /rooms/{id}/messages/{id}/replies →  Thread replies
DELETE /messages/{id}                →  Soft-delete
POST   /upload                       →  File upload
```

### WebSocket Events
```
ws://localhost:8000/ws/{room_id}?token=<jwt>

Client → Server:
  { type: "send_message",  message_text, parent_id? }
  { type: "typing" }
  { type: "reaction",      message_id, emoji }

Server → Client:
  { type: "receive_message",  id, room_id, user_id, username, message_text, ... }
  { type: "user_joined",      user_id, username }
  { type: "user_left",        user_id, username }
  { type: "typing",           typing_users: [] }
  { type: "reaction",         message_id, emoji, user_id }
  { type: "command_result",   success, message, data }
  { type: "system_message",   message }
```

---

## 🗄 Database Schema

```sql
users         (id, username, email, password_hash, role, status, is_banned, created_at)
rooms         (id, name, description, created_by, is_private, created_at)
room_members  (id, room_id, user_id, joined_at)
messages      (id, room_id, user_id, message_text, timestamp, is_deleted, parent_id, file_url, ...)
reactions     (id, message_id, user_id, emoji, created_at)
notifications (id, user_id, message, type, is_read, metadata, created_at)
```

---

## 🛠 Slash Commands

| Command | Roles | Description |
|---------|-------|-------------|
| `/create-room <name>` | admin, mod | Create a new channel |
| `/join <name>` | all | Join a channel |
| `/leave` | all | Leave current channel |
| `/kick <username>` | admin, mod | Kick user from room |
| `/ban <username>` | admin | Ban user from platform |
| `/unban <username>` | admin | Unban a user |
| `/status <online\|away\|offline>` | all | Set your presence status |
| `/users` | all | List room members |

---

## 📁 Project Structure

```
problemstatement01/
├── server/
│   ├── main.py           ← FastAPI app, lifespan, seeds
│   ├── config.py         ← Settings (pydantic-settings)
│   ├── database.py       ← Async SQLAlchemy engine
│   ├── models.py         ← ORM models
│   ├── auth.py           ← JWT + role-based access
│   ├── cache.py          ← Redis client + Pub/Sub + presence
│   ├── websocket.py      ← WebSocket handler
│   ├── websocket_manager.py ← Connection manager
│   ├── commands.py       ← Slash command parser
│   ├── requirements.txt
│   ├── .env
│   └── routes/
│       ├── users.py      ← /auth endpoints
│       ├── rooms.py      ← /rooms endpoints
│       └── messages.py   ← /messages + /upload endpoints
│
└── client/
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── index.css
        ├── api.js         ← Axios + interceptors
        ├── store.js       ← Zustand stores (auth, rooms, messages)
        ├── hooks/
        │   └── useWebSocket.js
        └── components/
            ├── AuthPage.jsx
            ├── ChatLayout.jsx
            ├── Sidebar.jsx
            ├── MessageList.jsx
            ├── MessageItem.jsx
            ├── MembersPanel.jsx
            └── UI.jsx
```

---

## 🔒 Security Notes

- Passwords are bcrypt-hashed
- JWT tokens expire in 7 days (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`)
- Banned users cannot authenticate
- Role checks are enforced server-side (cannot bypass from client)
- Change `SECRET_KEY` in `.env` before production

---

## 📈 Scaling

To run multiple server instances:
1. Ensure all instances point to the same **PostgreSQL** and **Redis**
2. Redis Pub/Sub automatically routes WebSocket messages between servers
3. Use a load balancer (nginx, Traefik) with **sticky sessions** or **Redis session storage**
#   n e x u x c h a t  
 