import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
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

  useEffect(() => {
    api<{ modules: Module[] }>('/modules')
      .then((r) => setModules(r.modules))
      .catch((e) => setError((e as Error).message))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">领域模块地图 · 可随时扩充</div>
          <h1>模块</h1>
        </div>
      </div>
      {error && <div className="error">{error}</div>}
      {loading && <div className="muted">加载中…</div>}
      <div className="module-list">
        {modules.map((m) => (
          <Link key={m.id} to={`/modules/${m.id}`} className={`card module-card status-${m.status}`}>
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
        ))}
      </div>
    </div>
  )
}
