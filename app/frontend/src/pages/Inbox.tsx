import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, del, patch, post } from '../api'
import type { InboxItem } from '../types'

export default function Inbox() {
  const [items, setItems] = useState<InboxItem[]>([])
  const [text, setText] = useState('')
  const [error, setError] = useState('')

  const load = async () => {
    try {
      const r = await api<{ items: InboxItem[] }>('/inbox')
      setItems(r.items)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const add = async (e: React.FormEvent) => {
    e.preventDefault()
    const content = text.trim()
    if (!content) return
    try {
      await post('/inbox', { content })
      setText('')
      await load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const toggle = async (item: InboxItem) => {
    try {
      await patch(`/inbox/${item.id}`, { converted: !item.converted })
      await load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const remove = async (item: InboxItem) => {
    try {
      await del(`/inbox/${item.id}`)
      await load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const open = items.filter((i) => !i.converted)
  const done = items.filter((i) => i.converted)

  return (
    <div className="page">
      <Link className="link" to="/more">
        ← 更多
      </Link>
      <div className="page-head">
        <div>
          <div className="eyebrow">想说但不会说 · 每周日挑 2–3 条写进下周模块</div>
          <h1>语块收件箱</h1>
        </div>
      </div>
      {error && <div className="error">{error}</div>}

      <form className="card stack" onSubmit={add}>
        <textarea
          className="input textarea"
          rows={2}
          placeholder="记一句中文或中英混杂，如：这个方案的成本太高，我们得换个思路"
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={500}
        />
        <button className="btn btn-primary" type="submit" disabled={!text.trim()}>
          记下
        </button>
      </form>

      <div className="card">
        <div className="goal-label">待处理（{open.length}）</div>
        {open.length === 0 && <div className="muted small">空空的，工作中遇到再记。</div>}
        {open.map((item) => (
          <div key={item.id} className="inbox-item">
            <button className="check-btn" title="标记已转化" onClick={() => toggle(item)}>
              ○
            </button>
            <div className="inbox-content">
              <div>{item.content}</div>
              <div className="muted small">{item.created_at.slice(0, 10)}</div>
            </div>
            <button className="icon-btn" title="删除" onClick={() => remove(item)}>
              ✕
            </button>
          </div>
        ))}
      </div>

      {done.length > 0 && (
        <div className="card">
          <div className="goal-label">已转化（{done.length}）</div>
          {done.map((item) => (
            <div key={item.id} className="inbox-item converted">
              <button className="check-btn on" title="恢复为待处理" onClick={() => toggle(item)}>
                ✓
              </button>
              <div className="inbox-content">
                <div>{item.content}</div>
              </div>
              <button className="icon-btn" title="删除" onClick={() => remove(item)}>
                ✕
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
