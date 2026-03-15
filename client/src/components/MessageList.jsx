import { useEffect, useRef, useCallback, useState } from 'react'
import { useMessageStore, useAuthStore } from '../store'
import MessageItem from './MessageItem'
import api from '../api'

const COMMANDS_HELP = [
  { cmd: '/create-room <name>', desc: 'Create a new room (admin/mod)' },
  { cmd: '/join <name>', desc: 'Join a room' },
  { cmd: '/leave', desc: 'Leave current room' },
  { cmd: '/kick <user>', desc: 'Kick a user (admin/mod)' },
  { cmd: '/ban <user>', desc: 'Ban a user (admin)' },
  { cmd: '/unban <user>', desc: 'Unban a user (admin)' },
  { cmd: '/status <online|away|offline>', desc: 'Set your status' },
  { cmd: '/users', desc: 'List room members' },
]

export default function MessageList({ roomId, sendMessage, sendTyping, sendReaction }) {
  const messages = useMessageStore((s) => s.messages)
  const typingUsers = useMessageStore((s) => s.typingUsers)
  const { setMessages } = useMessageStore()
  const { user } = useAuthStore()
  const bottomRef = useRef(null)
  const fileInputRef = useRef(null)

  const [text, setText] = useState('')
  const [replyTo, setReplyTo] = useState(null)
  const [showCommands, setShowCommands] = useState(false)
  const [uploading, setUploading] = useState(false)

  // Fetch history
  useEffect(() => {
    if (!roomId) return
    setMessages([])
    api.get(`/rooms/${roomId}/messages`).then((res) => {
      setMessages(res.data)
    }).catch(() => {})
  }, [roomId])

  // Auto-scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleChange = (e) => {
    const val = e.target.value
    setText(val)
    if (val.startsWith('/')) setShowCommands(true)
    else setShowCommands(false)
    // Typing indicator
    if (val) sendTyping()
  }

  const handleSend = () => {
    const trimmed = text.trim()
    if (!trimmed) return
    sendMessage(trimmed, replyTo?.id || null)
    setText('')
    setReplyTo(null)
    setShowCommands(false)
  }

  const handleFileUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setUploading(true)
    const formData = new FormData()
    formData.append('file', file)
    try {
      const res = await api.post('/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      sendMessage(`Shared a file: ${file.name}`, replyTo?.id || null, {
        file_url: res.data.file_url,
        file_name: res.data.file_name,
        file_type: res.data.file_type,
      })
      setReplyTo(null)
    } catch {
      import('react-hot-toast').then(({ default: toast }) => toast.error('Upload failed.'))
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  const insertCommand = (cmd) => {
    setText(cmd + ' ')
    setShowCommands(false)
  }

  return (
    <div className="chat-area">
      {/* Messages */}
      <div className="messages-list">
        {messages.length === 0 && (
          <div style={{ textAlign: 'center', color: 'var(--text-400)', fontSize: 14, padding: '40px 0' }}>
            No messages yet. Say something! 👋
          </div>
        )}
        {messages.map((msg) => (
          <MessageItem
            key={msg.id}
            msg={msg}
            onReact={sendReaction}
            onReply={setReplyTo}
            currentUserId={user?.id}
          />
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Typing indicator */}
      <div className="typing-indicator">
        {typingUsers.length > 0 && (
          <>
            <div className="typing-dots">
              <span /><span /><span />
            </div>
            <span>
              {typingUsers.slice(0, 3).join(', ')}
              {typingUsers.length > 1 ? ' are' : ' is'} typing...
            </span>
          </>
        )}
      </div>

      {/* Input area */}
      <div className="input-area" style={{ position: 'relative' }}>
        {/* Commands hint */}
        {showCommands && (
          <div className="commands-hint">
            {COMMANDS_HELP.map((c) => (
              <div
                key={c.cmd}
                style={{ padding: '3px 0', cursor: 'pointer', display: 'flex', gap: 8 }}
                onClick={() => insertCommand(c.cmd.split(' ')[0])}
              >
                <kbd>{c.cmd}</kbd>
                <span style={{ color: 'var(--text-400)' }}>{c.desc}</span>
              </div>
            ))}
          </div>
        )}

        {/* Reply banner */}
        {replyTo && (
          <div className="reply-banner">
            <span>↩ Replying to <strong>{replyTo.username}</strong>: {replyTo.message_text?.slice(0, 60)}</span>
            <button className="reply-banner-close" onClick={() => setReplyTo(null)}>✕</button>
          </div>
        )}

        <div className="input-box">
          {/* File upload */}
          <button
            className="input-btn"
            onClick={() => fileInputRef.current?.click()}
            title="Attach file"
            disabled={uploading}
          >
            {uploading ? '⏳' : '📎'}
          </button>
          <input
            ref={fileInputRef}
            type="file"
            style={{ display: 'none' }}
            onChange={handleFileUpload}
            accept="image/*,.pdf,.doc,.docx,.txt"
          />

          {/* Textarea */}
          <textarea
            className="input-textarea"
            rows={1}
            placeholder="Message or /command..."
            value={text}
            onChange={handleChange}
            onKeyDown={handleKeyDown}
          />

          {/* Send button */}
          <button
            className="input-btn send"
            onClick={handleSend}
            disabled={!text.trim()}
            title="Send (Enter)"
          >
            ➤
          </button>
        </div>
      </div>
    </div>
  )
}
