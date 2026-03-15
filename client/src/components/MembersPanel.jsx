import { useState } from 'react'
import { useRoomStore, useAuthStore } from '../store'
import { Avatar, Badge } from './UI'

const STATUS_COLORS = { online: '#22c55e', away: '#eab308', offline: '#64748b' }

export default function MembersPanel() {
  const members = useRoomStore((s) => s.members)
  const currentRoom = useRoomStore((s) => s.currentRoom)

  const online = members.filter((m) => m.status === 'online')
  const away   = members.filter((m) => m.status === 'away')
  const offline = members.filter((m) => m.status === 'offline')

  const renderGroup = (title, list) => {
    if (!list.length) return null
    return (
      <>
        <div className="member-group-title">{title} — {list.length}</div>
        {list.map((m) => (
          <div key={m.id} className="member-item">
            <Avatar username={m.username} avatarUrl={m.avatar_url} status={m.status} />
            <span className="member-name truncate">{m.username}</span>
            {m.role !== 'member' && <Badge role={m.role} />}
          </div>
        ))}
      </>
    )
  }

  return (
    <div className="members-panel">
      <div className="members-header">
        {currentRoom ? `#${currentRoom.name} Members` : 'Members'}
      </div>
      <div className="members-list">
        {members.length === 0 ? (
          <div style={{ padding: '12px 6px', fontSize: 13, color: 'var(--text-400)', textAlign: 'center' }}>
            No members yet.
          </div>
        ) : (
          <>
            {renderGroup('Online', online)}
            {renderGroup('Away', away)}
            {renderGroup('Offline', offline)}
          </>
        )}
      </div>

      {currentRoom && (
        <div className="online-count">
          <span className="online-dot" />
          {online.length} online
        </div>
      )}
    </div>
  )
}
