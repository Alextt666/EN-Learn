import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Link } from 'react-router-dom'
import { api, post } from '../api'
import Loading, { LoadingOverlay } from '../components/Loading'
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
  const [dragHeight, setDragHeight] = useState(0)
  const [savingOrder, setSavingOrder] = useState(false)
  const [notice, setNotice] = useState('')

  const modulesRef = useRef<Module[]>([])
  modulesRef.current = modules
  const dragIdRef = useRef<number | null>(null)
  dragIdRef.current = dragId
  const orderBeforeDrag = useRef<Module[] | null>(null)
  const pointerRef = useRef({ x: 0, y: 0 })
  const rafRef = useRef<number | null>(null)
  const ghostRef = useRef<HTMLDivElement | null>(null)
  const listRef = useRef<HTMLDivElement | null>(null)
  const cardRefs = useRef(new Map<number, HTMLDivElement>())
  const flipFromRef = useRef<Map<number, number> | null>(null)
  const moveFrameRef = useRef<() => void>(() => {})
  const persistRef = useRef<() => Promise<void>>(async () => {})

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

  // ---- drag & drop reorder ----
  // The dragged card is lifted out of the flow (floating ghost follows the
  // pointer) and a dashed placeholder slot opens between cards; neighbours
  // glide to make room (FLIP animation). Order is saved on drop.

  const moveFrame = () => {
    rafRef.current = null
    const id = dragIdRef.current
    if (id == null) return
    const { x, y } = pointerRef.current
    const listEl = listRef.current
    if (!listEl) return

    // auto-scroll near viewport edges (kept small so the page stays smooth)
    if (y < 90) window.scrollBy(0, -12)
    else if (y > window.innerHeight - 90) window.scrollBy(0, 12)

    // Insertion index from layout offsets (offsetTop ignores FLIP transforms and
    // is relative to .module-list, so page scrolling doesn't disturb it).
    const listTop = listEl.getBoundingClientRect().top
    const cards = Array.from(listEl.querySelectorAll<HTMLElement>('[data-module-id]'))
    const offsets = new Map<number, number>()
    let insertAt = 0
    for (const el of cards) {
      const cardId = Number(el.dataset.moduleId)
      const top = el.offsetTop
      offsets.set(cardId, top)
      const mid = listTop + top + el.offsetHeight / 2
      if (y > mid) insertAt += 1
      else break
    }

    const prev = modulesRef.current
    const from = prev.findIndex((m) => m.id === id)
    if (from < 0) return
    const rest = prev.filter((m) => m.id !== id)
    const target = Math.max(0, Math.min(insertAt, rest.length))
    if (from === target) return

    flipFromRef.current = offsets
    const next = [...rest]
    next.splice(target, 0, prev[from])
    setModules(next)
  }
  moveFrameRef.current = moveFrame

  // FLIP: after a reorder, animate every shifted card from its old top to its new top
  useLayoutEffect(() => {
    const from = flipFromRef.current
    if (!from) return
    flipFromRef.current = null
    const moved: { el: HTMLDivElement; dy: number }[] = []
    cardRefs.current.forEach((el, id) => {
      const oldTop = from.get(id)
      const newTop = el.offsetTop
      if (oldTop !== undefined && Math.abs(oldTop - newTop) > 0.5) {
        moved.push({ el, dy: oldTop - newTop })
      }
    })
    if (!moved.length) return
    moved.forEach(({ el, dy }) => {
      el.style.transition = 'none'
      el.style.transform = `translateY(${dy}px)`
    })
    void document.body.offsetHeight
    requestAnimationFrame(() => {
      moved.forEach(({ el }) => {
        el.style.transition = 'transform 0.22s cubic-bezier(0.22, 1, 0.36, 1)'
        el.style.transform = ''
      })
    })
  }, [modules])

  const persistOrder = async () => {
    const current = modulesRef.current
    const before = orderBeforeDrag.current
    orderBeforeDrag.current = null
    const changed = !!before && current.some((m, i) => m.id !== before[i]?.id)
    // clear FLIP inline styles once animations are done
    window.setTimeout(() => {
      cardRefs.current.forEach((el) => {
        el.style.transition = ''
        el.style.transform = ''
      })
    }, 260)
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
  persistRef.current = persistOrder

  const startDrag = (e: React.PointerEvent<HTMLButtonElement>, m: Module) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return
    e.preventDefault()
    e.stopPropagation()
    const cardEl = e.currentTarget.closest('[data-module-id]') as HTMLElement | null
    const h = cardEl ? cardEl.getBoundingClientRect().height : 120
    pointerRef.current = { x: e.clientX, y: e.clientY }
    orderBeforeDrag.current = modulesRef.current
    dragIdRef.current = m.id
    setDragHeight(h)
    setDragId(m.id)
    document.body.classList.add('dragging-active')

    // keep pointer events coming even after the dragged card unmounts
    try {
      document.body.setPointerCapture(e.pointerId)
    } catch {
      // ignore browsers that don't allow capture here
    }
    const preventTouch = (ev: TouchEvent) => {
      ev.preventDefault()
    }
    document.addEventListener('touchmove', preventTouch, { passive: false })

    const onMove = (ev: PointerEvent) => {
      pointerRef.current = { x: ev.clientX, y: ev.clientY }
      // move the floating ghost immediately (direct DOM write, no React render)
      const ghost = ghostRef.current
      if (ghost) {
        ghost.style.transform = `translate3d(${ev.clientX}px, ${ev.clientY}px, 0) translate(-50%, -130%)`
      }
      if (rafRef.current == null) {
        rafRef.current = requestAnimationFrame(() => moveFrameRef.current())
      }
    }
    const onUp = () => {
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('pointerup', onUp)
      window.removeEventListener('pointercancel', onUp)
      document.removeEventListener('touchmove', preventTouch)
      if (rafRef.current != null) {
        cancelAnimationFrame(rafRef.current)
        rafRef.current = null
      }
      document.body.classList.remove('dragging-active')
      dragIdRef.current = null
      setDragId(null)
      void persistRef.current()
    }
    window.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', onUp)
    window.addEventListener('pointercancel', onUp)
  }

  // place the ghost at the pointer as soon as it mounts
  useLayoutEffect(() => {
    if (dragId != null && ghostRef.current) {
      const { x, y } = pointerRef.current
      ghostRef.current.style.transform = `translate3d(${x}px, ${y}px, 0) translate(-50%, -130%)`
    }
  }, [dragId])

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
      {loading && <Loading minHeight={300} />}
      <div className="module-list" ref={listRef}>
        {modules.map((m) =>
          dragId === m.id ? (
            <div
              key={m.id}
              className="module-placeholder"
              style={{ height: dragHeight }}
              aria-hidden="true"
            >
              <span>松开放置到这里</span>
            </div>
          ) : (
            <div
              key={m.id}
              ref={(el) => {
                if (el) cardRefs.current.set(m.id, el)
                else cardRefs.current.delete(m.id)
              }}
              data-module-id={m.id}
              className={`card module-card status-${m.status}`}
            >
              <div className="module-head">
                <button
                  className="drag-handle"
                  title="拖拽调整顺序"
                  aria-label="拖拽调整顺序"
                  onPointerDown={(e) => startDrag(e, m)}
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
          ),
        )}
      </div>

      <LoadingOverlay show={switchingId !== null} label="切换中…" />

      {dragModule &&
        createPortal(
          <div
            ref={ghostRef}
            className="drag-ghost"
            style={{
              transform: `translate3d(${pointerRef.current.x}px, ${pointerRef.current.y}px, 0) translate(-50%, -130%)`,
            }}
            aria-hidden="true"
          >
            <span className="chip">{dragModule.code}</span>
            <span className="drag-ghost-title">{dragModule.title}</span>
          </div>,
          document.body,
        )}
    </div>
  )
}
