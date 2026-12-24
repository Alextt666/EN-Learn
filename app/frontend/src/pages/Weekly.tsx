import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, post } from '../api'
import Countdown from '../components/Countdown'
import { useRecorder } from '../hooks'
import { ACTION_TEXT, detectUsed, verdictTone } from '../lib'
import type { Chunk, Module, RecallChunk, WeeklyCurrent, WeeklyResult } from '../types'

const STEP_LABELS = ['听', '说', '记', '用']

interface NextModule {
  id: number
  code: string
  title: string
  week_no: number
}

function RatingRow({
  label,
  hint,
  value,
  onChange,
}: {
  label: string
  hint: string
  value: number | null
  onChange: (v: number) => void
}) {
  return (
    <div className="rating-row">
      <div>
        <div className="rating-label">{label}</div>
        <div className="muted small">{hint}</div>
      </div>
      <div className="seg">
        {[0, 1, 2].map((v) => (
          <button key={v} className={`seg-btn ${value === v ? 'on' : ''}`} onClick={() => onChange(v)}>
            {v}
          </button>
        ))}
      </div>
    </div>
  )
}

function ScoreSeg({
  options,
  value,
  onChange,
}: {
  options: { value: number; label: string }[]
  value: number
  onChange: (v: number) => void
}) {
  return (
    <div className="seg seg-wide">
      {options.map((o) => (
        <button key={o.value} className={`seg-btn ${value === o.value ? 'on' : ''}`} onClick={() => onChange(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  )
}

function ResultView({
  result,
  module,
  nextModule,
  onAdvance,
  advanced,
  advancing,
  onRetake,
}: {
  result: WeeklyResult
  module: Module | null
  nextModule: NextModule | null
  onAdvance: () => void
  advanced: boolean
  advancing: boolean
  onRetake: () => void
}) {
  const tone = verdictTone(result.verdict)
  const actionText = result.action_text || ACTION_TEXT[result.action] || ''
  const navigate = useNavigate()
  return (
    <div className="stack">
      <div className={`card result-card tone-${tone}`}>
        <div className="eyebrow">第 {result.week_no} 周 · {module?.code} 周测</div>
        <div className="result-total">
          {result.total}
          <span className="result-max">/ 20</span>
        </div>
        <div className={`chip chip-${tone} result-verdict`}>{result.verdict}</div>
        <div className="result-action">{actionText}</div>
      </div>

      <div className="card">
        <div className="goal-label">分项</div>
        <div className="score-grid">
          <div className="score-item">
            <div className="score-num">{result.listen_score}/3</div>
            <div className="muted small">听</div>
          </div>
          <div className="score-item">
            <div className="score-num">{result.speak_score}/8</div>
            <div className="muted small">说</div>
          </div>
          <div className="score-item">
            <div className="score-num">{result.recall_score}/5</div>
            <div className="muted small">记</div>
          </div>
          <div className="score-item">
            <div className="score-num">{result.use_score}/4</div>
            <div className="muted small">用</div>
          </div>
        </div>
        <div className="muted small">
          说：流利 {result.speak_fluency} · 语块 {result.speak_chunks} · 可懂 {result.speak_clarity} · 完整 {result.speak_completeness}
        </div>
        {result.notes && <div className="notes-box">备注：{result.notes}</div>}
      </div>

      {result.recording_id && (
        <div className="card">
          <div className="goal-label">本周口语录音</div>
          <audio className="audio" controls preload="none" src={`/api/recordings/${result.recording_id}/audio`} />
          <div className="muted small">以后每周同一道题，回听对比流利度和语块数。</div>
        </div>
      )}

      {result.action === 'advance' && nextModule && (
        <div className="card">
          {advanced ? (
            <div className="banner banner-green">
              已进入 {nextModule.code} · {nextModule.title}
            </div>
          ) : (
            <>
              <div className="goal-label">下一模块</div>
              <div className="next-module">
                第 {nextModule.week_no} 周 · {nextModule.code} {nextModule.title}
              </div>
              <button className="btn btn-primary btn-block" onClick={onAdvance} disabled={advancing}>
                {advancing ? '切换中…' : '进入下一模块 →'}
              </button>
            </>
          )}
        </div>
      )}

      <div className="btn-row">
        <button className="btn btn-primary" onClick={() => navigate('/')}>
          回今日
        </button>
        {result.action !== 'advance' && (
          <button className="btn btn-soft" onClick={onRetake}>
            重新测试
          </button>
        )}
        <Link className="btn btn-ghost" to="/progress">
          查看历史
        </Link>
      </div>
    </div>
  )
}

export default function Weekly() {
  const [current, setCurrent] = useState<WeeklyCurrent | null>(null)
  const [activeChunks, setActiveChunks] = useState<Chunk[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [step, setStep] = useState(0)
  const [dir, setDir] = useState<'none' | 'next' | 'prev'>('none')
  const [retake, setRetake] = useState(false)
  const [result, setResult] = useState<WeeklyResult | null>(null)
  const [nextModule, setNextModule] = useState<NextModule | null>(null)
  const [advanced, setAdvanced] = useState(false)
  const [advancing, setAdvancing] = useState(false)

  const [listen, setListen] = useState(0)
  const [fluency, setFluency] = useState<number | null>(null)
  const [chunksScore, setChunksScore] = useState<number | null>(null)
  const [clarity, setClarity] = useState<number | null>(null)
  const [completeness, setCompleteness] = useState<number | null>(null)
  const [recallMarks, setRecallMarks] = useState<Record<number, boolean>>({})
  const [recallRevealed, setRecallRevealed] = useState<Record<number, boolean>>({})
  const [quizRevealed, setQuizRevealed] = useState<Record<number, boolean>>({})
  const [writing, setWriting] = useState('')
  const [useScore, setUseScore] = useState(0)
  const [notes, setNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const rec = useRecorder()
  const [recordingId, setRecordingId] = useState<number | null>(null)
  const [recSaving, setRecSaving] = useState(false)
  const [recError, setRecError] = useState('')
  const uploadedRef = useRef<Blob | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [w, a] = await Promise.all([
        api<WeeklyCurrent>('/weekly/current'),
        api<{ module: Module | null; chunks: Chunk[] }>('/modules/active'),
      ])
      setCurrent(w)
      setActiveChunks(a.chunks)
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

  // auto-upload weekly speaking recording
  useEffect(() => {
    if (!rec.blob || rec.recording || uploadedRef.current === rec.blob) return
    if (!current?.module) return
    uploadedRef.current = rec.blob
    setRecSaving(true)
    setRecError('')
    rec.upload('weekly', { moduleId: current.module.id, weekNo: current.week_no })
      .then((r) => setRecordingId(r.id))
      .catch((e) => {
        uploadedRef.current = null
        setRecError((e as Error).message)
      })
      .finally(() => setRecSaving(false))
  }, [rec.blob, rec.recording])

  const module = current?.module ?? null
  const recallChunks: RecallChunk[] = current?.recall_chunks ?? []

  const detected = detectUsed(writing, activeChunks)
  useEffect(() => {
    setUseScore(Math.min(4, detected.length * 2))
  }, [writing])

  const go = (next: number) => {
    if (next === step) return
    setDir(next > step ? 'next' : 'prev')
    setStep(next)
  }

  const resetWizard = () => {
    setStep(0)
    setDir('none')
    setListen(0)
    setFluency(null)
    setChunksScore(null)
    setClarity(null)
    setCompleteness(null)
    setRecallMarks({})
    setRecallRevealed({})
    setQuizRevealed({})
    setWriting('')
    setUseScore(0)
    setNotes('')
    setResult(null)
    setAdvanced(false)
    setRecordingId(null)
    uploadedRef.current = null
    rec.reset()
  }

  const startRetake = () => {
    setRetake(true)
    resetWizard()
  }

  const submit = async () => {
    if (submitting) return
    setSubmitting(true)
    setError('')
    try {
      const res = await post<{ result: WeeklyResult; next_module: NextModule | null }>('/weekly', {
        listen_score: listen,
        speak_fluency: fluency ?? 0,
        speak_chunks: chunksScore ?? 0,
        speak_clarity: clarity ?? 0,
        speak_completeness: completeness ?? 0,
        recall_score: recallChunks.filter((c) => recallMarks[c.id] === true).length,
        use_score: useScore,
        notes,
        recording_id: recordingId,
      })
      setResult(res.result)
      setNextModule(res.next_module)
      setDir('next')
      setStep(4)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSubmitting(false)
    }
  }

  const advance = async () => {
    setAdvancing(true)
    try {
      await post('/modules/next', {})
      setAdvanced(true)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setAdvancing(false)
    }
  }

  if (loading) {
    return (
      <div className="page">
        <div className="page-head">
          <div>
            <div className="eyebrow">周测 · 满分 20，约 10 分钟</div>
            <h1>周测</h1>
          </div>
        </div>
        <div className="stepper">
          {STEP_LABELS.map((label, i) => (
            <div key={label} className={`stepper-item ${i === 0 ? 'active' : ''}`}>
              <span className="stepper-num">{i + 1}</span>
              <span>{label}</span>
            </div>
          ))}
        </div>
        <div className="card stack skeleton-card" aria-hidden="true">
          <div className="skeleton w40" />
          <div className="skeleton w100" />
          <div className="skeleton w80" />
          <div className="skeleton w60" />
          <div className="skeleton w100" />
          <div className="skeleton w40" />
        </div>
      </div>
    )
  }

  if (!module) {
    return (
      <div className="page">
        <div className="card empty-card">
          <h2>当前没有进行中的模块</h2>
          <p className="muted">去「更多 → 模块」查看全部模块。</p>
          <Link className="btn btn-primary" to="/modules">
            查看模块
          </Link>
        </div>
      </div>
    )
  }

  const speakSubtotal = (fluency ?? 0) + (chunksScore ?? 0) + (clarity ?? 0) + (completeness ?? 0)
  const speakRated = [fluency, chunksScore, clarity, completeness].every((v) => v !== null)
  const recallAnswered = recallChunks.length === 0 || recallChunks.every((c) => recallMarks[c.id] !== undefined)
  const recallScore = recallChunks.filter((c) => recallMarks[c.id] === true).length

  // existing result screen (before starting a retake)
  if (current?.existing && !retake && step !== 4) {
    return (
      <div className="page">
        <div className="page-head">
          <div>
            <div className="eyebrow">第 {module.week_no} 周 · {module.code}</div>
            <h1>周测</h1>
          </div>
        </div>
        {error && <div className="error">{error}</div>}
        <div className="wizard-step slide-next">
          <ResultView
            result={current.existing}
            module={module}
            nextModule={current.next_module ?? null}
            onAdvance={advance}
            advanced={advanced}
            advancing={advancing}
            onRetake={startRetake}
          />
        </div>
      </div>
    )
  }

  if (step === 4 && result) {
    return (
      <div className="page">
        <div className="page-head">
          <div>
            <div className="eyebrow">第 {module.week_no} 周 · {module.code}</div>
            <h1>周测结果</h1>
          </div>
        </div>
        {error && <div className="error">{error}</div>}
        <div className="wizard-step slide-next">
          <ResultView
            result={result}
            module={module}
            nextModule={nextModule}
            onAdvance={advance}
            advanced={advanced}
            advancing={advancing}
            onRetake={startRetake}
          />
        </div>
      </div>
    )
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">
            第 {module.week_no} 周 · {module.code} · 满分 20，约 10 分钟
          </div>
          <h1>周测</h1>
        </div>
      </div>

      <div className="stepper">
        {STEP_LABELS.map((label, i) => (
          <div key={label} className={`stepper-item ${i === step ? 'active' : i < step ? 'done' : ''}`}>
            <span className="stepper-num">{i < step ? '✓' : i + 1}</span>
            <span>{label}</span>
          </div>
        ))}
      </div>

      {error && <div className="error">{error}</div>}

      <div key={step} className={`wizard-step slide-${dir}`}>
      {step === 0 && (
        <div className="card stack">
          <div className="step-title">听 <span className="muted small">3 分</span></div>
          <p className="muted small">
            用一段没听过的 60 秒新材料，听两遍，回答 3 个理解问题。材料可用本周听力里没听过的一段。
          </p>
          <div className="prompt-box">
            <div className="material-title">{module.material_title}</div>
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
          </div>
          {module.quiz && module.quiz.length > 0 && (
            <div className="stack">
              <div className="field-label">理解题（先听再答，点开看参考答案）</div>
              {module.quiz.map((item, i) => (
                <div key={i} className="recall-row">
                  <div className="recall-zh">
                    {i + 1}. {item.q}
                  </div>
                  {quizRevealed[i] ? (
                    <div className="recall-en">{item.a}</div>
                  ) : (
                    <button
                      className="btn btn-soft btn-sm"
                      onClick={() => setQuizRevealed((r) => ({ ...r, [i]: true }))}
                    >
                      显示参考答案
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
          <div className="field-label">答对几题？</div>
          <ScoreSeg
            options={[
              { value: 0, label: '0' },
              { value: 1, label: '1' },
              { value: 2, label: '2' },
              { value: 3, label: '3 题' },
            ]}
            value={listen}
            onChange={setListen}
          />
          <button className="btn btn-primary btn-block" onClick={() => go(1)}>
            下一步：说 →
          </button>
        </div>
      )}

      {step === 1 && (
        <div className="card stack">
          <div className="step-title">说 <span className="muted small">4 分</span></div>
          <div className="prompt-box">
            <div className="field-label">固定题目（每周同一题，方便对比）</div>
            <div className="prompt-main">{module.speaking_prompt}</div>
          </div>
          <Countdown seconds={60} autoStart={rec.recording} onDone={rec.recording ? rec.stop : undefined} />
          <div className="rec-controls">
            <button
              className={`btn ${rec.recording ? 'btn-danger' : 'btn-soft'}`}
              onClick={() => {
                if (rec.recording) {
                  rec.stop()
                } else {
                  setRecordingId(null)
                  setRecError('')
                  rec.start()
                }
              }}
            >
              {rec.recording ? `⏹ 停止（${Math.floor(rec.seconds)}s）` : '🎙 录 60 秒'}
            </button>
            {recSaving && <span className="muted small">保存中…</span>}
            {recordingId && !recSaving && <span className="chip chip-green">已保存 ✓</span>}
          </div>
          {rec.error && <div className="error">{rec.error}</div>}
          {recError && <div className="error">{recError}</div>}
          {rec.url && !rec.recording && <audio className="audio" controls src={rec.url} />}

          <div className="field-label">听完自己的录音，按 0–2 自评</div>
          <RatingRow label="流利" hint="停顿 ≤2 次，没有长时间卡住" value={fluency} onChange={setFluency} />
          <RatingRow label="语块" hint="用上 ≥3 个本周语块" value={chunksScore} onChange={setChunksScore} />
          <RatingRow label="可懂" hint="对方能轻松听懂" value={clarity} onChange={setClarity} />
          <RatingRow label="完整" hint="回答了题目，有头有尾" value={completeness} onChange={setCompleteness} />
          <div className="muted small">说的得分：{speakSubtotal} / 8</div>

          <div className="btn-row">
            <button className="btn btn-ghost" onClick={() => go(0)}>
              ← 上一步
            </button>
            <button className="btn btn-primary" disabled={!speakRated} onClick={() => go(2)}>
              下一步：记 →
            </button>
          </div>
        </div>
      )}

      {step === 2 && (
        <div className="card stack">
          <div className="step-title">记 <span className="muted small">2 分 · 5 个语块</span></div>
          <p className="muted small">看中文说英文，说完点开答案自评。</p>
          {recallChunks.length === 0 && (
            <div className="banner banner-amber">
              这个模块还没有语块，先去「更多 → 模块」添加，或直接跳过（记 0 分）。
            </div>
          )}
          {recallChunks.map((c) => {
            const revealed = recallRevealed[c.id]
            const mark = recallMarks[c.id]
            return (
              <div key={c.id} className="recall-row">
                <div className="recall-zh">{c.zh}</div>
                {!revealed ? (
                  <button
                    className="btn btn-soft btn-sm"
                    onClick={() => setRecallRevealed((r) => ({ ...r, [c.id]: true }))}
                  >
                    显示答案
                  </button>
                ) : (
                  <>
                    <div className="recall-en">{c.en}</div>
                    <div className="seg">
                      <button
                        className={`seg-btn seg-ok ${mark === true ? 'on' : ''}`}
                        onClick={() => setRecallMarks((m) => ({ ...m, [c.id]: true }))}
                      >
                        对 ✓
                      </button>
                      <button
                        className={`seg-btn seg-no ${mark === false ? 'on' : ''}`}
                        onClick={() => setRecallMarks((m) => ({ ...m, [c.id]: false }))}
                      >
                        错 ✗
                      </button>
                    </div>
                  </>
                )}
              </div>
            )
          })}
          <div className="muted small">已答对 {recallScore} / {recallChunks.length}</div>
          <div className="btn-row">
            <button className="btn btn-ghost" onClick={() => go(1)}>
              ← 上一步
            </button>
            <button className="btn btn-primary" disabled={!recallAnswered} onClick={() => go(3)}>
              下一步：用 →
            </button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="card stack">
          <div className="step-title">用 <span className="muted small">1 分 · 写 2–3 句</span></div>
          <div className="prompt-box">{module.writing_prompt}</div>
          <textarea
            className="input textarea"
            rows={4}
            placeholder="写 2–3 句邮件或 IM，尽量用上本周语块…"
            value={writing}
            onChange={(e) => setWriting(e.target.value)}
          />
          <div className="detect-box">
            {detected.length > 0 ? (
              <>
                <div className="muted small">检测到用到的语块（{detected.length} 个）：</div>
                <ul className="detect-list">
                  {detected.map((c) => (
                    <li key={c.id}>{c.en}</li>
                  ))}
                </ul>
              </>
            ) : (
              <div className="muted small">还没检测到本周语块，试着用上 2 个（如：{activeChunks[0]?.en ?? '…'}）</div>
            )}
          </div>
          <div className="field-label">自评：用上了几个语块？</div>
          <ScoreSeg
            options={[
              { value: 0, label: '0 个' },
              { value: 2, label: '1 个' },
              { value: 4, label: '2 个及以上' },
            ]}
            value={useScore}
            onChange={setUseScore}
          />
          <textarea
            className="input textarea"
            rows={2}
            placeholder="备注（可选）：本周卡点、新想法…"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
          <div className="muted small">
            预计总分：{listen + speakSubtotal + recallScore + useScore} / 20（提交后计算判定）
          </div>
          <div className="btn-row">
            <button className="btn btn-ghost" onClick={() => go(2)}>
              ← 上一步
            </button>
            <button className="btn btn-primary" onClick={submit} disabled={submitting}>
              {submitting ? '提交中…' : '提交周测'}
            </button>
          </div>
        </div>
      )}
      </div>
    </div>
  )
}
