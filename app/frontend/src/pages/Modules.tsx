import { useEffect, useRef, useState } from 'react'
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
  const [dragId, setDragId] = useState<number | null>(null)
  const [savingOrder, setSavingOrder] = useState(false)
  const [notice, setNotice] = useState('')
  const orderBeforeDrag = useRef<Module[] | null>(null)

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

  const flash = (text: string) => {
    setNotice(text)
    window.setTimeout(() => setNotice(''), 2400)
  }

  const activate = async (m: Module) => {
    setSwitchingId(m.id)
    setError('')
    try {
      await post(`/modules/${m.id}/activate`, {})
      flash(`已切换到 ${m.code} · ${m.title}`)
      await load()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSwitchingId(null)
    }
  }

  // ---- drag & drop reorder (pointer events: works with mouse and touch) ----

  const startDrag = (e: React.PointerEvent<HTMLButtonElement>, m: Module) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return
    e.preventDefault()
    e.stopPropagation()
    e.currentTarget.setPointerCapture(e.pointerId)
    orderBeforeDrag.current = modules
    setDragId(m.id)
  }

  const moveDrag = (e: React.PointerEvent<HTMLButtonElement>) => {
    if (dragId == null) return
    const el = document.elementFromPoint(e.clientX, e.clientY)
    const card = el?.closest('[data-module-id]') as HTMLElement | null
    if (!card) return
    const overId = Number(card.dataset.moduleId)
    if (!overId || overId === dragId) return
    setModules((prev) => {
      const from = prev.findIndex((x) => x.id === dragId)
      const to = prev.findIndex((x) => x.id === overId)
      if (from < 0 || to < 0 || from === to) return prev
      const next = [...prev]
      const [moved] = next.splice(from, 1)
      next.splice(to, 0, moved)
      return next
    })
  }

  const endDrag = async () => {
    if (dragId == null) return
    const current = modules
    const before = orderBeforeDrag.current
    orderBeforeDrag.current = null
    setDragId(null)
    const changed = !!before && current.some((m, i) => m.id !== before[i]?.id)
    if (!changed) return
    setSavingOrder(true)
    setError('')
    try {
      await post('/modules/reorder', { module_ids: current.map((m) => m.id) })
      flash('学习顺序已保存')
    } catch (e) {
      setError((e as Error).message)
      if (before) setModules(before)
    } finally {
      setSavingOrder(false)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">拖动左侧手柄调整顺序 · 可随时切换当前学习模块</div>
          <h1>模块</h1>
        </div>
        {savingOrder && <div className="streak-chip">保存中…</div>}
      </div>
      {error && <div className="error">{error}</div>}
      {notice && <div className="banner banner-green">{notice}</div>}
      {loading && <div className="muted">加载中…</div>}
      <div className="module-list">
        {modules.map((m) => (
          <div
            key={m.id}
            data-module-id={m.id}
            className={`card module-card status-${m.status} ${dragId === m.id ? 'dragging' : ''}`}
          >
            <div className="module-head">
              <button
                className="drag-handle"
                title="拖拽调整顺序"
                aria-label="拖拽调整顺序"
                onPointerDown={(e) => startDrag(e, m)}
                onPointerMove={moveDrag}
                onPointerUp={endDrag}
                onPointerCancel={endDrag}
              >
                ⠿
              </button>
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
            </div>
            <div className="module-actions">
              {m.status === 'active' ? (
                <span className="chip chip-green">当前学习模块</span>
              ) : (
                <button
                  className="btn btn-soft btn-sm"
                  onClick={() => activate(m)}
                  disabled={switchingId === m.id || dragId !== null}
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
