import { useState, useRef, useCallback } from 'react'
import api from '../api'
import toast from 'react-hot-toast'

const EMOJI_LIST = ['👍', '❤️', '🔥', '😂', '😮', '😢', '👏', '🎉', '💯', '🚀']

export default function MessageItem({ msg, onReact, onReply, currentUserId }) {
  const [showEmoji, setShowEmoji] = useState(false)
  const isSystem = msg.type === 'system'
  const isOwn = msg.user_id === currentUserId

  const formatTime = (ts) => {
    if (!ts) return ''
    const d = new Date(ts)
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }

  const formatDate = (ts) => {
    if (!ts) return ''
    const d = new Date(ts)
    return d.toLocaleDateString([], { month: 'short', day: 'numeric' })
  }

  const handleDelete = async () => {
    try {
      await api.delete(`/messages/${msg.id}`)
      toast.success('Message deleted')
    } catch (e) {
      toast.error('Failed to delete message')
    }
  }

  if (isSystem) {
    return (
      <div className="system-message">
        ─── {msg.message_text} ───
      </div>
    )
  }

  const isImage = msg.file_type?.startsWith('image/')

  return (
    <div className="message">
      <div className="avatar" style={{ alignSelf: 'flex-start', marginTop: 2 }}>
        {(msg.username || '?').slice(0, 2).toUpperCase()}
      </div>

      <div className="message-body">
        <div className="message-header">
          <span className={`message-author`}>
            {msg.username || 'Unknown'}
          </span>
          <span className="message-time">{formatTime(msg.timestamp)}</span>
        </div>

        {msg.parent_id && (
          <div style={{
            fontSize: 12, color: 'var(--text-400)',
            padding: '3px 8px',
            background: 'var(--bg-700)',
            borderLeft: '2px solid var(--brand-500)',
            borderRadius: 4,
            marginBottom: 4
          }}>
            ↪ Replying to thread
          </div>
        )}

        {msg.message_text && (
          <div className="message-text">{msg.message_text}</div>
        )}

        {/* File attachment */}
        {msg.file_url && (
          isImage ? (
            <img
              src={msg.file_url}
              alt={msg.file_name}
              className="img-attachment"
            />
          ) : (
            <div className="file-attachment">
              <span className="file-icon">📎</span>
              <div className="file-info">
                <div className="file-name truncate">{msg.file_name}</div>
                <div className="file-size">{msg.file_type}</div>
              </div>
              <a href={msg.file_url} download={msg.file_name} className="file-download" target="_blank" rel="noopener noreferrer">
                ⬇
              </a>
            </div>
          )
        )}

        {/* Reactions */}
        {msg.reactions?.length > 0 && (
          <div className="reactions-row">
            {msg.reactions.map((r) => (
              <button
                key={r.emoji}
                className="reaction-chip"
                onClick={() => onReact(msg.id, r.emoji)}
                title={`${r.count} reaction(s)`}
              >
                {r.emoji} <span className="count">{r.count}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Hover action buttons */}
      <div className="message-actions">
        {/* Quick emoji reactions */}
        {EMOJI_LIST.slice(0, 5).map((e) => (
          <button
            key={e}
            className="message-action-btn"
            onClick={() => onReact(msg.id, e)}
            title={`React ${e}`}
          >
            {e}
          </button>
        ))}
        <button className="message-action-btn" onClick={() => onReply(msg)} title="Reply">↩</button>
        {isOwn && (
          <button className="message-action-btn" onClick={handleDelete} title="Delete" style={{ color: 'var(--danger)' }}>🗑</button>
        )}
      </div>
    </div>
  )
}
