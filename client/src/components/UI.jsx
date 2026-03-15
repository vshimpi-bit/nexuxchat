export function Avatar({ username = '?', avatarUrl = null, size = '', status = null }) {
  const initials = username.slice(0, 2).toUpperCase()
  const colors = [
    'linear-gradient(135deg,#7c6af7,#e879f9)',
    'linear-gradient(135deg,#3b82f6,#06b6d4)',
    'linear-gradient(135deg,#f59e0b,#ef4444)',
    'linear-gradient(135deg,#10b981,#3b82f6)',
    'linear-gradient(135deg,#ec4899,#8b5cf6)',
  ]
  const color = colors[username.charCodeAt(0) % colors.length]

  return (
    <div className={`avatar ${size}`} style={{ background: avatarUrl ? 'none' : color }}>
      {avatarUrl
        ? <img src={avatarUrl} alt={username} style={{ width: '100%', height: '100%', borderRadius: '50%', objectFit: 'cover' }} />
        : initials
      }
      {status && <span className={`status-dot ${status}`} />}
    </div>
  )
}

export function Spinner() {
  return <span className="spinner" />
}

export function Badge({ role }) {
  return (
    <span className={`member-role-badge badge-${role}`}>{role}</span>
  )
}
