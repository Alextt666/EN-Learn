import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, post } from '../api'
import Countdown from '../components/Countdown'
import { speakChunk, useRecorder } from '../hooks'
import type { Chunk, DailyLog, Module, ReviewCard, TodayData } from '../types'

type StepKey = 'listen' | 'chunks' | 'shadow' | 'speak'

const STEPS: { key: StepKey; title: string; min: number; desc: string; icon: string }[] = [
  { key: 'listen', title: '听', min: 3, desc: '反复听本周材料，听到能跟出大意', icon: '🎧' },
  { key: 'chunks', title: '收语块', min: 3, desc: '复习到期卡片，从材料里收 2–3 句整句', icon: '🃏' },
  { key: 'shadow', title: '跟读', min: 2, desc: '同步出声，练节奏，不纠结每个词', icon: '🗣️' },
  { key: 'speak', title: '自言自语', min: 2, desc: '用本周语块说 2–3 句并录音，说错没关系', icon: '🎙️' },
]

function StepDone({ done, onDone }: { done: boolean; onDone: () => void }) {
  if (done) return <div className="step-done">✓ 已完成</div>
  return (
    <button className="btn btn-primary btn-block" onClick={onDone}>
      标记完成
    </button>
  )
}

function ListenBody({ module, done, onDone }: { module: Module; done: boolean; onDone: () => void }) {
  const [showText, setShowText] = useState(false)
  return (
    <div className="stack">
      <div>
        <div className="material-title">{module.material_title}</div>
        {module.material_url && (
          <a className="link" href={module.material_url} target="_blank" rel="noreferrer">
            打开材料 ↗
          </a>
        )}
        <p className="muted small">{module.material_note}</p>
      </div>
      {module.material_audio && (
        <>
          <audio
            className="audio"
            controls
            preload="none"
            src={`/api/modules/${module.id}/material-audio`}
          />
          <div className="btn-row">
            <button className="btn btn-ghost btn-sm" onClick={() => setShowText((s) => !s)}>
              {showText ? '隐藏原文' : '显示原文'}
            </button>
          </div>
          {showText && module.material_text && (
            <div className="prompt-box material-text">{module.material_text}</div>
          )}
        </>
      )}
      <Countdown seconds={180} onDone={done ? undefined : onDone} />
      <StepDone done={done} onDone={onDone} />
    </div>
  )
}

function ChunksBody({ due, done, onDone }: { due: number; done: boolean; onDone: () => void }) {
  const [open, setOpen] = useState(false)
  const [cards, setCards] = useState<ReviewCard[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const toggle = async () => {
    if (open) {
      setOpen(false)
      return
    }
    setOpen(true)
    if (cards.length > 0) return
    setLoading(true)
    setError('')
    try {
      const res = await api<{ cards: ReviewCard[] }>('/review/queue')
      setCards(res.cards)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="stack">
      <p className="muted small">看中文说英文，再点开答案自评。收新语块时只挑 2–3 句，做成整句卡。</p>
      {due > 0 ? (
        <>
          <Link className="btn btn-primary btn-block" to="/review">
            去复习 {due} 张到期卡片 →
          </Link>
          <button className="btn btn-ghost btn-sm btn-block" onClick={toggle}>
            {open ? '收起待复习列表' : `展开查看待复习内容（${due}）`}
          </button>
          {open && (
            <div className="due-list">
              {loading && <div className="muted small">加载中…</div>}
              {error && <div className="error">{error}</div>}
              {!loading && !error && cards.length === 0 && (
                <div className="muted small">暂无到期卡片</div>
              )}
              {cards.map((c) => (
                <div key={c.chunk_id} className="due-row">
                  <span className="chip">{c.module_code}</span>
                  <div className="due-text">
                    <div className="chunk-en">{c.en}</div>
                    <div className="chunk-zh muted">{c.zh}</div>
                  </div>
                  <button
                    className="icon-btn"
                    title="朗读"
                    onClick={() => speakChunk(c.chunk_id, c.en)}
                  >
                    🔊
                  </button>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <div className="chip chip-green">今天没有到期卡片，可以只收新语块</div>
      )}
      <StepDone done={done} onDone={onDone} />
    </div>
  )
}

function ShadowRow({ chunk, moduleId }: { chunk: Chunk; moduleId: number }) {
  const rec = useRecorder()
  const [saved, setSaved] = useState(false)
  const [saveError, setSaveError] = useState('')
  const uploadedRef = useRef<Blob | null>(null)

  useEffect(() => {
    if (!rec.blob || rec.recording || uploadedRef.current === rec.blob) return
    uploadedRef.current = rec.blob
    setSaveError('')
    rec.upload('shadow', { moduleId })
      .then(() => setSaved(true))
      .catch((e) => {
        uploadedRef.current = null
        setSaveError((e as Error).message)
      })
  }, [rec.blob, rec.recording])

  const toggle = () => {
    if (rec.recording) {
      rec.stop()
    } else {
      setSaved(false)
      setSaveError('')
      rec.start()
    }
  }

  return (
    <div className="chunk-row">
      <div className="chunk-text">
        <div className="chunk-en">{chunk.en}</div>
        <div className="chunk-zh muted">{chunk.zh}</div>
      </div>
      <div className="chunk-actions">
        <button className="icon-btn" title="朗读" onClick={() => speakChunk(chunk.id, chunk.en)}>
          🔊
        </button>
        <button
          className={`icon-btn ${rec.recording ? 'recording' : ''}`}
          title={rec.recording ? '停止录音' : '跟读录音'}
          onClick={toggle}
        >
          {rec.recording ? '⏹' : '🎙'}
        </button>
      </div>
      {rec.recording && <div className="rec-line">录音中 {Math.floor(rec.seconds)}s…</div>}
      {rec.error && <div className="error">{rec.error}</div>}
      {rec.url && !rec.recording && <audio className="audio" controls src={rec.url} />}
      {saved && <div className="saved">已保存 ✓</div>}
      {saveError && <div className="error">{saveError}</div>}
    </div>
  )
}

function ShadowBody({ chunks, moduleId, done, onDone }: { chunks: Chunk[]; moduleId: number; done: boolean; onDone: () => void }) {
  return (
    <div className="stack">
      <p className="muted small">先听原声，再跟着同步说一遍并录音，回听对比节奏。</p>
      {chunks.length === 0 ? (
        <div className="muted small">这个模块还没有语块，去“更多 → 模块”里添加。</div>
      ) : (
        <div className="chunk-list">
          {chunks.map((c) => (
            <ShadowRow key={c.id} chunk={c} moduleId={moduleId} />
          ))}
        </div>
      )}
      <StepDone done={done} onDone={onDone} />
    </div>
  )
}

function SpeakBody({ module, done, onDone }: { module: Module; done: boolean; onDone: () => void }) {
  const rec = useRecorder()
  const [saved, setSaved] = useState(false)
  const [saveError, setSaveError] = useState('')
  const uploadedRef = useRef<Blob | null>(null)
  const prompt = module.roleplay_prompt || module.speaking_prompt

  useEffect(() => {
    if (!rec.blob || rec.recording || uploadedRef.current === rec.blob) return
    uploadedRef.current = rec.blob
    setSaveError('')
    rec.upload('selftalk', { moduleId: module.id })
      .then(() => setSaved(true))
      .catch((e) => {
        uploadedRef.current = null
        setSaveError((e as Error).message)
      })
  }, [rec.blob, rec.recording])

  const toggle = () => {
    if (rec.recording) {
      rec.stop()
    } else {
      setSaved(false)
      setSaveError('')
      rec.start()
    }
  }

  return (
    <div className="stack">
      <Countdown seconds={120} />
      <div className="prompt-box">{prompt}</div>
      <p className="muted small">说错没关系，先求量；录音会存下来，方便以后回听对比。</p>
      <div className="rec-controls">
        <button className={`btn ${rec.recording ? 'btn-danger' : 'btn-soft'}`} onClick={toggle}>
          {rec.recording ? `⏹ 停止（${Math.floor(rec.seconds)}s）` : '🎙 开始录音'}
        </button>
        {saved && <span className="chip chip-green">已保存 ✓</span>}
      </div>
      {rec.error && <div className="error">{rec.error}</div>}
      {rec.url && !rec.recording && <audio className="audio" controls src={rec.url} />}
      {saveError && <div className="error">{saveError}</div>}
      <StepDone done={done} onDone={onDone} />
    </div>
  )
}

export default function Today() {
  const [data, setData] = useState<TodayData | null>(null)
  const [chunks, setChunks] = useState<Chunk[]>([])
  const [open, setOpen] = useState<StepKey | null>(null)
  const [error, setError] = useState('')
  const [inboxText, setInboxText] = useState('')
  const [inboxMsg, setInboxMsg] = useState('')

  const load = useCallback(async () => {
    try {
      const [t, a] = await Promise.all([
        api<TodayData>('/today'),
        api<{ module: Module | null; chunks: Chunk[] }>('/modules/active'),
      ])
      setData(t)
      setChunks(a.chunks)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const mark = async (step: StepKey) => {
    try {
      const res = await post<{ log: DailyLog; streak: number }>('/today/step', { step })
      setData((d) => (d ? { ...d, log: res.log, streak: res.streak } : d))
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const addInbox = async (e: React.FormEvent) => {
    e.preventDefault()
    const content = inboxText.trim()
    if (!content) return
    try {
      await post('/inbox', { content })
      setInboxText('')
      setInboxMsg('已记入收件箱 ✓')
      window.setTimeout(() => setInboxMsg(''), 2000)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  if (!data) {
    return <div className="page"><div className="muted">加载中…</div></div>
  }

  const module = data.module
  if (!module) {
    return (
      <div className="page">
        <div className="card empty-card">
          <h2>当前没有进行中的模块</h2>
          <p className="muted">去「更多 → 模块」查看全部模块，或在周测完成后进入下一模块。</p>
          <Link className="btn btn-primary" to="/modules">
            查看模块
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">
            第 {module.week_no} 周 · {module.code} · {module.domain}
          </div>
          <h1>{module.title}</h1>
        </div>
        <div className="streak-chip" title="连续完成天数">
          🔥 {data.streak} 天
        </div>
      </div>

      <div className="card goal-card">
        <div className="goal-label">本周目标</div>
        <div className="goal-text">{module.goal}</div>
        <div className="chips-row">
          <span className="chip">待复习 {data.due_count}</span>
          <span className="chip">语块 {chunks.length}</span>
          {data.log.completed === 1 && <span className="chip chip-green">今日已完成</span>}
        </div>
      </div>

      {data.log.completed === 1 && (
        <div className="banner banner-green">今日完成 🎉 连续 {data.streak} 天，明天见。</div>
      )}

      {error && <div className="error">{error}</div>}

      <div className="step-list">
        {STEPS.map((s) => {
          const done = data.log[s.key] === 1
          const isOpen = open === s.key
          return (
            <div key={s.key} className={`card step-card ${done ? 'done' : ''} ${isOpen ? 'open' : ''}`}>
              <button className="step-head" onClick={() => setOpen(isOpen ? null : s.key)}>
                <span className="step-ico">{s.icon}</span>
                <span className="step-main">
                  <span className="step-title">
                    {s.title} <span className="muted small">{s.min} 分钟</span>
                  </span>
                  <span className="step-desc">{s.desc}</span>
                </span>
                <span className={`step-check ${done ? 'on' : ''}`}>{done ? '✓' : ''}</span>
              </button>
              {isOpen && (
                <div className="step-body">
                  {s.key === 'listen' && <ListenBody module={module} done={done} onDone={() => mark('listen')} />}
                  {s.key === 'chunks' && <ChunksBody due={data.due_count} done={done} onDone={() => mark('chunks')} />}
                  {s.key === 'shadow' && (
                    <ShadowBody chunks={chunks} moduleId={module.id} done={done} onDone={() => mark('shadow')} />
                  )}
                  {s.key === 'speak' && <SpeakBody module={module} done={done} onDone={() => mark('speak')} />}
                </div>
              )}
            </div>
          )
        })}
      </div>

      <form className="card inbox-quick" onSubmit={addInbox}>
        <div className="goal-label">语块收件箱</div>
        <div className="inbox-quick-row">
          <input
            className="input"
            placeholder="工作中想说但不会说？记一句…"
            value={inboxText}
            onChange={(e) => setInboxText(e.target.value)}
            maxLength={500}
          />
          <button className="btn btn-soft" type="submit" disabled={!inboxText.trim()}>
            记下
          </button>
        </div>
        {inboxMsg && <div className="saved">{inboxMsg}</div>}
      </form>
    </div>
  )
}
