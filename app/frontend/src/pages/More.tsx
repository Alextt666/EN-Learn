import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, post } from '../api'
import type { ProgressData, User } from '../types'

export default function More() {
  const [inboxOpen, setInboxOpen] = useState<number | null>(null)
  const [user, setUser] = useState<User | null>(null)

  useEffect(() => {
    api<{ user: User }>('/auth/me')
      .then((r) => setUser(r.user))
      .catch(() => {})
    api<ProgressData>('/progress')
      .then((p) => setInboxOpen(p.stats.inbox_open))
      .catch(() => {})
  }, [])

  const logout = async () => {
    try {
      await post('/auth/logout', {})
    } catch {
      // ignore
    }
    window.dispatchEvent(new Event('speak10:unauthorized'))
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">Speak10</div>
          <h1>更多</h1>
        </div>
        {user && (
          <div className="streak-chip">
            {user.username}
            {user.is_admin === 1 ? ' · 管理员' : ''}
          </div>
        )}
      </div>

      <div className="card menu-card">
        <Link className="menu-item" to="/modules">
          <span className="menu-ico">📚</span>
          <span className="menu-main">
            <span className="menu-title">模块</span>
            <span className="muted small">查看路线、语块和材料，添加新语块</span>
          </span>
          <span className="menu-arrow">›</span>
        </Link>
        <Link className="menu-item" to="/inbox">
          <span className="menu-ico">📥</span>
          <span className="menu-main">
            <span className="menu-title">语块收件箱</span>
            <span className="muted small">工作中想说但不会说的表达，每周日挑 2–3 条</span>
          </span>
          {inboxOpen !== null && inboxOpen > 0 && <span className="badge">{inboxOpen}</span>}
          <span className="menu-arrow">›</span>
        </Link>
        {user?.is_admin === 1 && (
          <Link className="menu-item" to="/users">
            <span className="menu-ico">👥</span>
            <span className="menu-main">
              <span className="menu-title">用户管理</span>
              <span className="muted small">添加用户、重置密码、删除账号</span>
            </span>
            <span className="menu-arrow">›</span>
          </Link>
        )}
      </div>

      <div className="card">
        <div className="goal-label">使用说明</div>
        <ul className="help-list muted small">
          <li>每个账号的打卡、复习进度、周测和录音相互独立；语块和音频内容由管理员统一维护。</li>
          <li>每天 10 分钟：听 3′ → 收语块 3′ → 跟读 2′ → 自言自语 2′；状态差就只做 2 分钟保底。</li>
          <li>周日 10 分钟周测：听 3 + 说 8 + 记 5 + 用 4 = 20 分，≥14 通过并进入下一模块。</li>
          <li>数据都存在你自己的服务器上；手机浏览器可“添加到主屏幕”当应用用。</li>
          <li>朗读播放 TOS 上的预生成音频，录音用浏览器麦克风（需 HTTPS 或 localhost）。</li>
        </ul>
      </div>

      <button className="btn btn-ghost btn-block" onClick={logout}>
        退出登录
      </button>
    </div>
  )
}
