import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, post } from '../api'
import type { Module } from '../types'

const STATUS_LABEL: Record<string, string> = {
  active: '进行中',
  done: '已完成',
  planned: '计划',
}

export default function Modules() {
  const [modules, setModules] = useState<Module[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [switchingId, setSwitchingId] = useState<number | null>(null)
  const [notice, setNotice] = useState('')

  const load = async () => {
    try {
      const r = await api<{ modules: Module[] }>('/modules')
      setModules(r.modules)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const activate = async (m: Module) => {
    setSwitchingId(m.id)
    setError('')
    try {
      await post(`/modules/${m.id}/activate`, {})
      setNotice(`已切换到 ${m.code} · ${m.title}`)
      window.setTimeout(() => setNotice(''), 2400)
      await load()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSwitchingId(null)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">领域模块地图 · 可随时切换当前学习模块</div>
          <h1>模块</h1>
        </div>
      </div>
      {error && <div className="error">{error}</div>}
      {notice && <div className="banner banner-green">{notice}</div>}
      {loading && <div className="muted">加载中…</div>}
      <div className="module-list">
        {modules.map((m) => (
          <div key={m.id} className={`card module-card status-${m.status}`}>
            <Link to={`/modules/${m.id}`} className="module-link">
              <div className="module-top">
                <span className="chip">{m.code}</span>
                <span className="muted small">第 {m.week_no} 周 · {m.domain}</span>
                <span className={`chip chip-${m.status === 'active' ? 'green' : m.status === 'done' ? 'blue' : 'plain'}`}>
                  {STATUS_LABEL[m.status] ?? m.status}
                </span>
              </div>
              <div className="module-title">{m.title}</div>
              <div className="muted small">{m.goal}</div>
              <div className="module-meta muted small">
                语块 {m.chunk_count ?? 0} · 已学 {(m.learned_count ?? 0)}
              </div>
            </Link>
            <div className="module-actions">
              {m.status === 'active' ? (
                <span className="chip chip-green">当前学习模块</span>
              ) : (
                <button
                  className="btn btn-soft btn-sm"
                  onClick={() => activate(m)}
                  disabled={switchingId === m.id}
                >
                  {switchingId === m.id ? '切换中…' : '设为当前模块'}
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
