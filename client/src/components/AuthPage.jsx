import { useState } from 'react'
import { useAuthStore } from '../store'
import toast from 'react-hot-toast'

export default function AuthPage() {
  const [tab, setTab] = useState('login')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const { login, register } = useAuthStore()

  const [form, setForm] = useState({ username: '', email: '', password: '' })
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (tab === 'login') {
        await login(form.email, form.password)
        toast.success('Welcome back!')
      } else {
        if (!form.username.trim()) { setError('Username is required'); setLoading(false); return }
        await register(form.username, form.email, form.password)
        toast.success('Account created!')
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-logo">
          <div className="auth-logo-icon">⚡</div>
          <h1>NexusChat</h1>
          <p>Real-time team communication</p>
        </div>

        <div className="auth-tabs">
          <div className={`auth-tab${tab === 'login' ? ' active' : ''}`} onClick={() => { setTab('login'); setError('') }}>
            Sign In
          </div>
          <div className={`auth-tab${tab === 'register' ? ' active' : ''}`} onClick={() => { setTab('register'); setError('') }}>
            Create Account
          </div>
        </div>

        {error && <div className="auth-error">⚠ {error}</div>}

        <form onSubmit={handleSubmit}>
          {tab === 'register' && (
            <div className="form-group">
              <label className="form-label">Username</label>
              <input className="form-input" placeholder="cooluser" value={form.username} onChange={set('username')} required />
            </div>
          )}
          <div className="form-group">
            <label className="form-label">Email</label>
            <input className="form-input" type="email" placeholder="you@company.com" value={form.email} onChange={set('email')} required />
          </div>
          <div className="form-group">
            <label className="form-label">Password</label>
            <input className="form-input" type="password" placeholder="••••••••" value={form.password} onChange={set('password')} required minLength={6} />
          </div>
          <button type="submit" className="btn btn-primary" disabled={loading} style={{ marginTop: 8 }}>
            {loading ? <span className="spinner" /> : tab === 'login' ? '→ Sign In' : '→ Create Account'}
          </button>
        </form>

        {tab === 'login' && (
          <p style={{ marginTop: 16, textAlign: 'center', fontSize: 13, color: 'var(--text-400)' }}>
            Default admin: <strong style={{ color: 'var(--text-200)' }}>admin@nexuschat.local</strong> / <strong style={{ color: 'var(--text-200)' }}>Admin@123</strong>
          </p>
        )}
      </div>
    </div>
  )
}
