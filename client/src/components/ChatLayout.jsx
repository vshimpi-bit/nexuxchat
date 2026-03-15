import { useState } from 'react'
import { useRoomStore, useMessageStore, useAuthStore } from '../store'
import api from '../api'
import toast from 'react-hot-toast'
import { useWebSocket } from '../hooks/useWebSocket'
import MessageList from './MessageList'
import MembersPanel from './MembersPanel'
import Sidebar from './Sidebar'

export default function ChatLayout() {
  const { currentRoom } = useRoomStore()
  const { unreadCount } = useMessageStore()
  const { user } = useAuthStore()
  const [search, setSearch] = useState('')

  const { sendMessage, sendTyping, sendReaction } = useWebSocket(currentRoom?.id)

  return (
    <div className="app-layout">
      <Sidebar />

      <div className="main-content">
        {/* Top Bar */}
        <div className="topbar">
          {currentRoom ? (
            <>
              <div className="topbar-room">
                <span className="hash">#</span>
                {currentRoom.name}
              </div>
              {currentRoom.description && (
                <span className="topbar-desc">{currentRoom.description}</span>
              )}
            </>
          ) : (
            <div className="topbar-room" style={{ color: 'var(--text-400)' }}>
              Select a channel
            </div>
          )}

          <div className="topbar-actions">
            <div className="search-box">
              <span>🔍</span>
              <input
                placeholder="Search..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <button className="topbar-btn" title="Notifications">
              🔔
              {unreadCount > 0 && <span className="notif-badge" />}
            </button>

            <button className="topbar-btn" title={`Signed in as ${user?.username} (${user?.role})`}>
              👤
            </button>
          </div>
        </div>

        {/* Body */}
        <div style={{ flex: 1, display: 'flex', minHeight: 0 }}>
          {currentRoom ? (
            <MessageList
              roomId={currentRoom.id}
              sendMessage={sendMessage}
              sendTyping={sendTyping}
              sendReaction={sendReaction}
            />
          ) : (
            <div className="welcome-screen">
              <div className="welcome-icon">⚡</div>
              <h2 className="welcome-title">Welcome to NexusChat</h2>
              <p className="welcome-desc">
                Select a channel from the left sidebar to start chatting.
                Use <strong>/commands</strong> to manage rooms and users.
              </p>
              <div style={{
                marginTop: 16,
                background: 'var(--bg-800)',
                borderRadius: 12,
                padding: '16px 24px',
                fontSize: 13,
                color: 'var(--text-300)',
                textAlign: 'left',
                lineHeight: 2,
              }}>
                <div><kbd style={{ background: 'var(--bg-600)', padding: '2px 6px', borderRadius: 4 }}>/create-room name</kbd> — Create room</div>
                <div><kbd style={{ background: 'var(--bg-600)', padding: '2px 6px', borderRadius: 4 }}>/join name</kbd> — Join a room</div>
                <div><kbd style={{ background: 'var(--bg-600)', padding: '2px 6px', borderRadius: 4 }}>/kick username</kbd> — Kick user</div>
                <div><kbd style={{ background: 'var(--bg-600)', padding: '2px 6px', borderRadius: 4 }}>/ban username</kbd> — Ban user</div>
              </div>
            </div>
          )}

          <MembersPanel />
        </div>
      </div>
    </div>
  )
}
