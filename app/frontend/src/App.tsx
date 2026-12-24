import { useEffect, useState } from 'react'
import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { api } from './api'
import Loading from './components/Loading'
import { applyMode, getStoredMode, saveMode, type ResolvedTheme, type ThemeMode } from './theme'
import Inbox from './pages/Inbox'
import Login from './pages/Login'
import ModuleDetail from './pages/ModuleDetail'
import Modules from './pages/Modules'
import More from './pages/More'
import Progress from './pages/Progress'
import Review from './pages/Review'
import Today from './pages/Today'
import Users from './pages/Users'
import Weekly from './pages/Weekly'
import type { User } from './types'

const NAV = [
  { to: '/', label: '今日', icon: '🎧' },
  { to: '/review', label: '复习', icon: '🃏' },
  { to: '/weekly', label: '周测', icon: '📝' },
  { to: '/progress', label: '进度', icon: '📊' },
  { to: '/more', label: '更多', icon: '⋯' },
]

function BottomNav() {
  const loc = useLocation()
  return (
    <nav className="bottom-nav">
      {NAV.map((item) => {
        const active =
          item.to === '/'
            ? loc.pathname === '/'
            : loc.pathname === item.to || loc.pathname.startsWith(item.to + '/')
        return (
          <Link key={item.to} to={item.to} className={active ? 'active' : ''}>
            <span className="nav-ico">{item.icon}</span>
            <span>{item.label}</span>
          </Link>
        )
      })}
    </nav>
  )
}

function SunIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
    </svg>
  )
}

function MoonIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
    </svg>
  )
}

function Topbar({ user }: { user: User | null }) {
  const [mode, setMode] = useState<ThemeMode>(() => getStoredMode())
  const [resolved, setResolved] = useState<ResolvedTheme>(() => applyMode(getStoredMode()))

  useEffect(() => {
    setResolved(applyMode(mode))
    const mq = window.matchMedia?.('(prefers-color-scheme: dark)')
    if (!mq) return
    const onChange = () => {
      if (mode === 'system') setResolved(applyMode('system'))
    }
    mq.addEventListener?.('change', onChange)
    return () => mq.removeEventListener?.('change', onChange)
  }, [mode])

  const toggle = () => {
    const next: ThemeMode = resolved === 'dark' ? 'light' : 'dark'
    saveMode(next)
    setMode(next)
  }

  const label = resolved === 'dark' ? '切换到浅色模式' : '切换到深色模式'
  return (
    <header className="topbar">
      <Link to="/" className="topbar-brand">
        <span className="topbar-logo">10</span>
        <span>Speak10</span>
      </Link>
      <div className="topbar-right">
        {user && <span className="topbar-user" title={user.is_admin ? '管理员' : '成员'}>{user.username}</span>}
        <button className="theme-toggle" onClick={toggle} aria-label={label} title={label}>
          {resolved === 'dark' ? <SunIcon /> : <MoonIcon />}
        </button>
      </div>
    </header>
  )
}

export default function App() {
  const [auth, setAuth] = useState<'loading' | 'in' | 'out'>('loading')
  const [user, setUser] = useState<User | null>(null)

  useEffect(() => {
    api<{ ok: boolean; user: User }>('/auth/me')
      .then((r) => {
        setUser(r.user)
        setAuth('in')
      })
      .catch(() => setAuth('out'))
    const onUnauthorized = () => {
      setUser(null)
      setAuth('out')
    }
    window.addEventListener('speak10:unauthorized', onUnauthorized)
    return () => window.removeEventListener('speak10:unauthorized', onUnauthorized)
  }, [])

  if (auth === 'loading') {
    return (
      <div className="center-screen">
        <Loading />
      </div>
    )
  }
  if (auth === 'out') {
    return <Login onSuccess={() => setAuth('in')} />
  }

  return (
    <div className="app-shell">
      <Topbar user={user} />
      <Routes>
        <Route path="/" element={<Today />} />
        <Route path="/review" element={<Review />} />
        <Route path="/weekly" element={<Weekly />} />
        <Route path="/progress" element={<Progress />} />
        <Route path="/more" element={<More />} />
        <Route path="/modules" element={<Modules />} />
        <Route path="/modules/:id" element={<ModuleDetail />} />
        <Route path="/inbox" element={<Inbox />} />
        <Route path="/users" element={<Users />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <BottomNav />
    </div>
  )
}
