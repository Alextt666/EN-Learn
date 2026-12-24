import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, del, post } from '../api'
import Loading from '../components/Loading'
import { speakChunk } from '../hooks'
import type { Chunk, Module, User } from '../types'

export default function ModuleDetail() {
  const { id } = useParams()
  const [module, setModule] = useState<Module | null>(null)
  const [chunks, setChunks] = useState<Chunk[]>([])
  const [isAdmin, setIsAdmin] = useState(false)
  const [error, setError] = useState('')
  const [en, setEn] = useState('')
  const [zh, setZh] = useState('')
  const [tip, setTip] = useState('')
  const [adding, setAdding] = useState(false)

  const load = useCallback(async () => {
    try {
      const [r, me] = await Promise.all([
        api<{ module: Module; chunks: Chunk[] }>(`/modules/${id}`),
        api<{ user: User }>('/auth/me'),
      ])
      setModule(r.module)
      setChunks(r.chunks)
      setIsAdmin(me.user.is_admin === 1)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  const addChunk = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!en.trim() || adding) return
    setAdding(true)
    try {
      await post(`/modules/${id}/chunks`, { en: en.trim(), zh: zh.trim(), tip: tip.trim() })
      setEn('')
      setZh('')
      setTip('')
      await load()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setAdding(false)
    }
  }

  const archive = async (chunkId: number) => {
    try {
      await del(`/chunks/${chunkId}`)
      await load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  if (!module) {
    return (
      <div className="page">
        <Link className="link" to="/modules">
          ← 全部模块
        </Link>
        {error ? <div className="error">{error}</div> : <Loading minHeight={300} />}
      </div>
    )
  }

  return (
    <div className="page">
      <Link className="link" to="/modules">
        ← 全部模块
      </Link>
      <div className="page-head">
        <div>
          <div className="eyebrow">
            第 {module.week_no} 周 · {module.code} · {module.domain}
          </div>
          <h1>{module.title}</h1>
        </div>
      </div>
      {error && <div className="error">{error}</div>}

      <div className="card">
        <div className="goal-label">场景目标</div>
        <div>{module.goal}</div>
      </div>

      <div className="card">
        <div className="goal-label">输入材料</div>
        <div className="material-title">{module.material_title || '—'}</div>
        {module.material_url && (
          <a className="link" href={module.material_url} target="_blank" rel="noreferrer">
            打开材料 ↗
          </a>
        )}
        <div className="muted small">{module.material_note}</div>
        {module.material_audio && (
          <audio
            className="audio"
            controls
            preload="none"
            src={`/api/modules/${module.id}/material-audio`}
          />
        )}
        {module.material_text && <div className="prompt-box material-text">{module.material_text}</div>}
      </div>

      <div className="card">
        <div className="goal-label">口语 / 写作任务</div>
        <div className="small"><span className="strong">周六口语：</span>{module.roleplay_prompt || '—'}</div>
        <div className="small"><span className="strong">周测固定题：</span>{module.speaking_prompt || '—'}</div>
        <div className="small"><span className="strong">写作：</span>{module.writing_prompt || '—'}</div>
      </div>

      <div className="card">
        <div className="goal-label">语块清单（{chunks.length}）</div>
        {chunks.length === 0 && <div className="muted small">还没有语块，从真实工作场景里收 8–10 句加进来。</div>}
        <div className="chunk-list">
          {chunks.map((c) => (
            <div key={c.id} className="chunk-row">
              <div className="chunk-text">
                <div className="chunk-en">{c.en}</div>
                <div className="chunk-zh muted">{c.zh}</div>
                {c.tip && <div className="muted small">提示：{c.tip}</div>}
                <div className="muted small">
                  复习 {c.reps ?? 0} 次 · 下次 {c.due ? c.due.slice(0, 10) : '-'}
                </div>
              </div>
              <div className="chunk-actions">
                <button className="icon-btn" title="朗读" onClick={() => speakChunk(c.id, c.en)}>
                  🔊
                </button>
                {isAdmin && (
                  <button className="icon-btn" title="归档" onClick={() => archive(c.id)}>
                    🗑
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {isAdmin ? (
        <form className="card stack" onSubmit={addChunk}>
          <div className="goal-label">添加语块</div>
          <input className="input" placeholder="英文整句，如 Let me walk you through it." value={en} onChange={(e) => setEn(e.target.value)} maxLength={300} />
          <input className="input" placeholder="中文 / 场景" value={zh} onChange={(e) => setZh(e.target.value)} maxLength={300} />
          <input className="input" placeholder="使用提示（可选）" value={tip} onChange={(e) => setTip(e.target.value)} maxLength={300} />
          <button className="btn btn-primary" type="submit" disabled={!en.trim() || adding}>
            {adding ? '添加中…' : '添加'}
          </button>
        </form>
      ) : (
        <div className="muted small">语块和音频内容由管理员维护；你的复习进度独立记录。</div>
      )}
    </div>
  )
}
