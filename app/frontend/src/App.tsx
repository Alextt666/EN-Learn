import { useEffect, useState } from 'react'
import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { api } from './api'
import Inbox from './pages/Inbox'
import Login from './pages/Login'
import ModuleDetail from './pages/ModuleDetail'
import Modules from './pages/Modules'
import More from './pages/More'
import Progress from './pages/Progress'
import Review from './pages/Review'
import Today from './pages/Today'
import Weekly from './pages/Weekly'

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

export default function App() {
  const [auth, setAuth] = useState<'loading' | 'in' | 'out'>('loading')

  useEffect(() => {
    api('/auth/me')
      .then(() => setAuth('in'))
      .catch(() => setAuth('out'))
    const onUnauthorized = () => setAuth('out')
    window.addEventListener('speak10:unauthorized', onUnauthorized)
    return () => window.removeEventListener('speak10:unauthorized', onUnauthorized)
  }, [])

  if (auth === 'loading') {
    return <div className="center-screen muted">加载中…</div>
  }
  if (auth === 'out') {
    return <Login onSuccess={() => setAuth('in')} />
  }

  return (
    <div className="app-shell">
      <Routes>
        <Route path="/" element={<Today />} />
        <Route path="/review" element={<Review />} />
        <Route path="/weekly" element={<Weekly />} />
        <Route path="/progress" element={<Progress />} />
        <Route path="/more" element={<More />} />
        <Route path="/modules" element={<Modules />} />
        <Route path="/modules/:id" element={<ModuleDetail />} />
        <Route path="/inbox" element={<Inbox />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <BottomNav />
    </div>
  )
}
