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
  const [dragPoint, setDragPoint] = useState({ x: 0, y: 0 })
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

  useEffect(() => {
    document.body.classList.toggle('dragging-active', dragId !== null)
    return () => document.body.classList.remove('dragging-active')
  }, [dragId])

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

  // ---- drag & drop reorder (pointer events: mouse + touch) ----
  // While dragging, the dragged card becomes a dashed placeholder slot and
  // the other cards shift to make room; the order is saved on drop.

  const startDrag = (e: React.PointerEvent<HTMLButtonElement>, m: Module) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return
    e.preventDefault()
    e.stopPropagation()
    e.currentTarget.setPointerCapture(e.pointerId)
    orderBeforeDrag.current = modules
    setDragId(m.id)
    setDragPoint({ x: e.clientX, y: e.clientY })
  }

  const moveDrag = (e: React.PointerEvent<HTMLButtonElement>) => {
    if (dragId == null) return
    setDragPoint({ x: e.clientX, y: e.clientY })

    // auto-scroll when the pointer gets close to the viewport edges
    if (e.clientY < 90) window.scrollBy(0, -14)
    else if (e.clientY > window.innerHeight - 90) window.scrollBy(0, 14)

    // insertion index among the other cards, by comparing pointer Y with midpoints
    const others = Array.from(
      document.querySelectorAll<HTMLElement>('[data-module-id]'),
    ).filter((el) => Number(el.dataset.moduleId) !== dragId)
    let insertAt = 0
    for (const el of others) {
      const rect = el.getBoundingClientRect()
      if (e.clientY > rect.top + rect.height / 2) insertAt += 1
      else break
    }

    setModules((prev) => {
      const from = prev.findIndex((m) => m.id === dragId)
      if (from < 0) return prev
      const rest = prev.filter((m) => m.id !== dragId)
      const target = Math.max(0, Math.min(insertAt, rest.length))
      if (from === target) return prev
      const next = [...rest]
      next.splice(target, 0, prev[from])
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

  // ---- restore default (week_no) order ----

  const defaultOrder = [...modules].sort((a, b) => a.week_no - b.week_no || a.id - b.id)
  const isDefaultOrder = modules.every((m, i) => m.id === defaultOrder[i]?.id)

  const restoreDefault = async () => {
    if (isDefaultOrder || savingOrder || dragId !== null) return
    const before = modules
    setSavingOrder(true)
    setError('')
    setModules(defaultOrder)
    try {
      await post('/modules/reorder', { module_ids: defaultOrder.map((m) => m.id) })
      flash('已恢复默认顺序')
    } catch (e) {
      setError((e as Error).message)
      setModules(before)
    } finally {
      setSavingOrder(false)
    }
  }

  const dragModule = dragId != null ? modules.find((m) => m.id === dragId) : null

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">拖动左侧手柄调整顺序 · 可随时切换当前学习模块</div>
          <h1>模块</h1>
        </div>
        {savingOrder && <div className="streak-chip">保存中…</div>}
      </div>

      {!loading && modules.length > 0 && (
        <div className="modules-toolbar">
          <span className="muted small">按住卡片左侧 ⠿ 拖动排序，松手自动保存</span>
          <button
            className="btn btn-ghost btn-sm"
            onClick={restoreDefault}
            disabled={isDefaultOrder || savingOrder || dragId !== null}
            title={isDefaultOrder ? '当前已是默认顺序' : '按周次恢复默认顺序'}
          >
            恢复默认顺序
          </button>
        </div>
      )}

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

      {dragModule && (
        <div
          className="drag-ghost"
          style={{ left: dragPoint.x, top: dragPoint.y }}
          aria-hidden="true"
        >
          <span className="chip">{dragModule.code}</span>
          <span className="drag-ghost-title">{dragModule.title}</span>
        </div>
      )}
    </div>
  )
}
