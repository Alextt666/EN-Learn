import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, post } from '../api'
import { speakChunk } from '../hooks'
import type { ReviewCard } from '../types'

const GRADES = [
  { grade: 0, label: '忘记', cls: 'grade-again' },
  { grade: 1, label: '困难', cls: 'grade-hard' },
  { grade: 2, label: '良好', cls: 'grade-good' },
  { grade: 3, label: '简单', cls: 'grade-easy' },
]

export default function Review() {
  const [cards, setCards] = useState<ReviewCard[]>([])
  const [due, setDue] = useState(0)
  const [currentIdx, setCurrentIdx] = useState(0)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [revealed, setRevealed] = useState(false)
  const [reviewed, setReviewed] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await api<{ cards: ReviewCard[]; due: number }>('/review/queue')
      setCards(res.cards)
      setDue(res.due)
      setCurrentIdx(0)
      setPickerOpen(false)
      setRevealed(false)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const current = cards[currentIdx]

  const grade = useCallback(
    async (g: number) => {
      if (!current) return
      try {
        const res = await post<{ leech: boolean; remaining: number }>(`/review/${current.chunk_id}`, { grade: g })
        const n = cards.length
        const nextIdx = Math.max(0, Math.min(currentIdx, n - 2))
        setCards((cs) => cs.filter((_, i) => i !== currentIdx))
        setCurrentIdx(nextIdx)
        setRevealed(false)
        setReviewed((count) => count + 1)
        setDue(res.remaining)
        if (res.leech) {
          setNotice('连续忘记 3 次，已从你的复习队列移出')
          window.setTimeout(() => setNotice(''), 2500)
        }
      } catch (e) {
        setError((e as Error).message)
      }
    },
    [current, cards.length, currentIdx],
  )

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!current) return
      if (e.code === 'Space') {
        e.preventDefault()
        if (!revealed) {
          setRevealed(true)
          speakChunk(current.chunk_id, current.en)
        }
        return
      }
      if (revealed && ['1', '2', '3', '4'].includes(e.key)) {
        grade(Number(e.key) - 1)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [current, revealed, grade])

  const total = cards.length + reviewed
  const pct = total ? Math.round((reviewed / total) * 100) : 0

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">整句卡片 · 看中文说英文</div>
          <h1>复习</h1>
        </div>
        {!loading && cards.length > 0 && (
          <button
            className={`streak-chip picker-trigger ${pickerOpen ? 'open' : ''}`}
            onClick={() => setPickerOpen((o) => !o)}
            aria-expanded={pickerOpen}
            title="查看并选择待复习卡片"
          >
            待复习 {due}
            <span className="picker-caret">▾</span>
          </button>
        )}
      </div>

      {cards.length > 0 && current && (
        <div className={`picker-collapse ${pickerOpen ? 'open' : ''}`} aria-hidden={!pickerOpen}>
          <div className="picker-collapse-inner">
            <div className="card picker-panel">
              <div className="picker-head">
                <span className="muted small">
                  选择要复习的卡片（{cards.length} 张到期，可不按推荐顺序）
                </span>
                <button
                  className="btn btn-ghost btn-sm"
                  tabIndex={pickerOpen ? 0 : -1}
                  onClick={() => setPickerOpen(false)}
                >
                  收起
                </button>
              </div>
              <div className="picker-list">
                {cards.map((c, i) => (
                  <button
                    key={c.chunk_id}
                    className={`picker-item ${i === currentIdx ? 'on' : ''}`}
                    tabIndex={pickerOpen ? 0 : -1}
                    onClick={() => {
                      setCurrentIdx(i)
                      setRevealed(false)
                      setPickerOpen(false)
                    }}
                  >
                    <span className="chip">{c.module_code}</span>
                    <span className="picker-text">{c.zh}</span>
                    {i === currentIdx && <span className="picker-now">当前</span>}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {error && <div className="error">{error}</div>}
      {notice && <div className="banner banner-amber">{notice}</div>}

      {loading && <div className="muted">加载中…</div>}

      {!loading && !current && (
        <div className="card empty-card">
          <div className="big-emoji">🎉</div>
          <h2>{reviewed > 0 ? `本轮复习完成，共 ${reviewed} 张` : '今天没有到期的卡片'}</h2>
          <p className="muted">保持节奏，明天再来；新收的语块会自动出现在队列里。</p>
          <div className="btn-row">
            <Link className="btn btn-primary" to="/">
              回今日
            </Link>
            <button className="btn btn-soft" onClick={load}>
              再检查一次
            </button>
          </div>
        </div>
      )}

      {!loading && current && (
        <>
          <div className="progress-wrap">
            <div className="progress-bar">
              <div className="progress-fill" style={{ width: `${pct}%` }} />
            </div>
            <div className="muted small">
              已复习 {reviewed} · 队列剩余 {cards.length}
            </div>
          </div>

          <div className="card flash-card">
            <div className="flash-meta">
              <span className="chip">{current.module_code}</span>
              <span className="muted small">{current.module_title}</span>
            </div>
            <div className="flash-zh">{current.zh}</div>
            {current.tip && <div className="muted small">提示：{current.tip}</div>}

            {!revealed ? (
              <button
                className="btn btn-primary btn-block btn-lg"
                onClick={() => {
                  setRevealed(true)
                  speakChunk(current.chunk_id, current.en)
                }}
              >
                显示答案（空格）
              </button>
            ) : (
              <div className="flash-answer">
                <div className="flash-en">{current.en}</div>
                <button className="btn btn-ghost btn-sm" onClick={() => speakChunk(current.chunk_id, current.en)}>
                  🔊 再听一遍
                </button>
                <div className="grade-grid">
                  {GRADES.map((g) => (
                    <button key={g.grade} className={`grade-btn ${g.cls}`} onClick={() => grade(g.grade)}>
                      <span className="grade-label">{g.label}</span>
                      <span className="grade-interval">{current.previews[g.grade]}</span>
                      <span className="grade-key">{g.grade + 1}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
          <p className="muted small center">快捷键：空格显示答案 · 1–4 评分</p>
        </>
      )}
    </div>
  )
}
