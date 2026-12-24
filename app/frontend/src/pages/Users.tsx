import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, del, patch, post } from '../api'
import type { User } from '../types'

export default function Users() {
  const [users, setUsers] = useState<User[]>([])
  const [me, setMe] = useState<User | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [isAdmin, setIsAdmin] = useState(false)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      const [r, m] = await Promise.all([
        api<{ users: User[] }>('/users'),
        api<{ user: User }>('/auth/me'),
      ])
      setUsers(r.users)
      setMe(m.user)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const flash = (text: string) => {
    setNotice(text)
    window.setTimeout(() => setNotice(''), 2200)
  }

  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!username.trim() || password.length < 3) {
      setError('用户名必填，密码至少 3 位')
      return
    }
    setBusy(true)
    setError('')
    try {
      await post('/users', { username: username.trim(), password, is_admin: isAdmin })
      setUsername('')
      setPassword('')
      setIsAdmin(false)
      flash('用户已创建')
      await load()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const resetPassword = async (u: User) => {
    const pw = window.prompt(`为 ${u.username} 设置新密码（至少 3 位）`)
    if (!pw) return
    try {
      await patch(`/users/${u.id}`, { password: pw })
      flash(`已重置 ${u.username} 的密码`)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const remove = async (u: User) => {
    if (!window.confirm(`删除用户 ${u.username} 及其全部学习进度？此操作不可恢复。`)) return
    try {
      await del(`/users/${u.id}`)
      await load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <div className="page">
      <Link className="link" to="/more">
        ← 更多
      </Link>
      <div className="page-head">
        <div>
          <div className="eyebrow">管理员 · 每个账号进度独立</div>
          <h1>用户管理</h1>
        </div>
      </div>

      {error && <div className="error">{error}</div>}
      {notice && <div className="banner banner-green">{notice}</div>}

      {me?.is_admin && (
        <form className="card stack" onSubmit={create}>
          <div className="goal-label">添加用户</div>
          <input
            className="input"
            placeholder="用户名（登录用，不区分大小写）"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            maxLength={32}
            autoCapitalize="none"
            spellCheck={false}
          />
          <input
            className="input"
            type="password"
            placeholder="初始密码（至少 3 位）"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            maxLength={128}
            autoComplete="new-password"
          />
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={isAdmin}
              onChange={(e) => setIsAdmin(e.target.checked)}
            />
            <span>设为管理员（可管理用户和语块内容）</span>
          </label>
          <button className="btn btn-primary" type="submit" disabled={busy || !username.trim() || password.length < 3}>
            {busy ? '创建中…' : '创建用户'}
          </button>
        </form>
      )}

      {me?.is_admin && (
        <div className="card">
          <div className="goal-label">全部用户（{users.length}）</div>
          {users.map((u) => (
            <div key={u.id} className="user-row">
              <div className="user-info">
                <div className="user-name">
                  {u.username}
                  {u.is_admin === 1 && <span className="chip chip-green">管理员</span>}
                  {me?.id === u.id && <span className="chip">当前账号</span>}
                </div>
                <div className="muted small">
                  创建于 {(u.created_at || '').slice(0, 10)} · 已完成模块 {u.modules_done ?? 0} · 复习 {u.reviews ?? 0} 次
                </div>
              </div>
              <div className="user-actions">
                <button className="btn btn-soft btn-sm" onClick={() => resetPassword(u)}>
                  重置密码
                </button>
                <button
                  className="btn btn-ghost btn-sm"
                  onClick={() => remove(u)}
                  disabled={me?.id === u.id}
                  title={me?.id === u.id ? '不能删除当前登录账号' : '删除用户及其进度'}
                >
                  删除
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
