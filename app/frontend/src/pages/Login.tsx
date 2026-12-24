import { useState } from 'react'
import { post } from '../api'

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [username, setUsername] = useState(() => {
    try {
      return localStorage.getItem('speak10-last-username') || ''
    } catch {
      return ''
    }
  })
  const [password, setPassword] = useState('')
  const [remember, setRemember] = useState(true)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    const name = username.trim()
    if (!name || !password || busy) return
    setBusy(true)
    setError('')
    try {
      await post('/auth/login', { username: name, password, remember })
      try {
        localStorage.setItem('speak10-last-username', name)
      } catch {
        // ignore
      }
      onSuccess()
    } catch (err) {
      setError((err as Error).message || '登录失败')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-screen">
      <form className="card login-card" onSubmit={submit}>
        <div className="brand-mark">10</div>
        <h1>Speak10</h1>
        <p className="muted">每天 10 分钟，把英语用起来</p>
        <input
          className="input"
          type="text"
          placeholder="用户名"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoFocus
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
        />
        <input
          className="input"
          type="password"
          placeholder="密码"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
        />
        {error && <div className="error">{error}</div>}
        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={remember}
            onChange={(e) => setRemember(e.target.checked)}
          />
          <span>记住登录（30 天内免登录）</span>
        </label>
        <button className="btn btn-primary btn-block" type="submit" disabled={busy || !username.trim() || !password}>
          {busy ? '登录中…' : '进入'}
        </button>
        <p className="muted small login-hint">每个账号有独立的学习进度 · 数据保存在你自己的服务器</p>
      </form>
    </div>
  )
}
