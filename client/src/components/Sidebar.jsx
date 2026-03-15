import { useState } from 'react'
import { useRoomStore, useAuthStore } from '../store'
import { Avatar } from './UI'
import api from '../api'
import toast from 'react-hot-toast'

function CreateRoomModal({ onClose }) {
  const [name, setName] = useState('')
  const [desc, setDesc] = useState('')
  const [loading, setLoading] = useState(false)
  const addRoom = useRoomStore((s) => s.addRoom)

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!name.trim()) return
    setLoading(true)
    try {
      const res = await api.post('/rooms', { name, description: desc })
      addRoom(res.data)
      toast.success(`#${res.data.name} created!`)
      onClose()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create room')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal">
        <div className="modal-title">Create a Room</div>
        <form onSubmit={handleCreate}>
          <div className="form-group">
            <label className="form-label">Room Name</label>
            <input
              className="form-input"
              placeholder="e.g. devops"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              autoFocus
            />
          </div>
          <div className="form-group">
            <label className="form-label">Description (optional)</label>
            <input
              className="form-input"
              placeholder="What's this room about?"
              value={desc}
              onChange={(e) => setDesc(e.target.value)}
            />
          </div>
          <div style={{ display: 'flex', gap: 10, marginTop: 8 }}>
            <button type="button" className="btn" style={{ background: 'var(--bg-600)', color: 'var(--text-100)', flex: 1 }} onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={loading} style={{ flex: 1 }}>
              {loading ? 'Creating...' : '→ Create Room'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function Sidebar() {
  const { rooms, currentRoom, setCurrentRoom, fetchRooms } = useRoomStore()
  const { user, logout } = useAuthStore()
  const [showCreate, setShowCreate] = useState(false)
  const [joiningId, setJoiningId] = useState(null)

  const canCreate = user?.role === 'admin' || user?.role === 'moderator'

  const handleJoinAndSelect = async (room) => {
    // Auto-join if not already a member (try join API silently)
    try {
      await api.post(`/rooms/${room.id}/join`)
      await fetchRooms()
    } catch (e) {
      // Already joined or error — both OK
    }
    setCurrentRoom(room)
  }

  return (
    <>
      <div className="sidebar">
        {/* Header / Logo */}
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <div className="sidebar-logo-icon">⚡</div>
            NexusChat
          </div>
        </div>

        {/* Channels section */}
        <div className="sidebar-section">
          <div className="sidebar-section-title">
            Channels
            {canCreate && (
              <button onClick={() => setShowCreate(true)} title="Create Room">＋</button>
            )}
          </div>
        </div>

        <div className="sidebar-rooms">
          {rooms.length === 0 ? (
            <div style={{ padding: '8px 8px', fontSize: 12, color: 'var(--text-400)' }}>
              No rooms yet.
            </div>
          ) : (
            rooms.map((room) => (
              <div
                key={room.id}
                className={`room-item${currentRoom?.id === room.id ? ' active' : ''}`}
                onClick={() => handleJoinAndSelect(room)}
              >
                <span className="hash">#</span>
                <span className="truncate">{room.name}</span>
                {room.member_count > 0 && (
                  <span className="room-item-count">{room.member_count}</span>
                )}
              </div>
            ))
          )}
        </div>

        {/* User panel */}
        <div className="sidebar-user">
          <Avatar username={user?.username || '?'} size="sm" status="online" />
          <div className="sidebar-user-info">
            <div className="sidebar-user-name truncate">{user?.username}</div>
            <div className="sidebar-user-role">{user?.role}</div>
          </div>
          <button
            onClick={logout}
            title="Sign out"
            style={{ color: 'var(--text-400)', fontSize: 16, padding: '4px' }}
          >
            ⎋
          </button>
        </div>
      </div>

      {showCreate && <CreateRoomModal onClose={() => setShowCreate(false)} />}
    </>
  )
}
