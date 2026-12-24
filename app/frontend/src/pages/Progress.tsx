import { useEffect, useState } from 'react'
import { api } from '../api'
import Loading from '../components/Loading'
import { shortDate, verdictTone } from '../lib'
import type { ProgressData, Recording } from '../types'

export default function Progress() {
  const [data, setData] = useState<ProgressData | null>(null)
  const [recordings, setRecordings] = useState<Recording[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      api<ProgressData>('/progress'),
      api<{ recordings: Recording[] }>('/recordings?kind=weekly&limit=12'),
    ])
      .then(([p, r]) => {
        setData(p)
        setRecordings(r.recordings)
      })
      .catch((e) => setError((e as Error).message))
  }, [])

  if (!data) {
    return (
      <div className="page">
        {error ? <div className="error">{error}</div> : <Loading minHeight={320} />}
      </div>
    )
  }

  const { stats, results } = data

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <div className="eyebrow">看趋势，不看单词量</div>
          <h1>进度</h1>
        </div>
        {stats.active_module && (
          <div className="streak-chip">
            第 {stats.active_module.week_no} 周 · {stats.active_module.code}
          </div>
        )}
      </div>

      <div className="stat-grid">
        <div className="card stat-card">
          <div className="stat-num">🔥 {stats.streak}</div>
          <div className="muted small">连续打卡（天）</div>
        </div>
        <div className="card stat-card">
          <div className="stat-num">{stats.active_cards}</div>
          <div className="muted small">活跃卡片</div>
        </div>
        <div className="card stat-card">
          <div className="stat-num">{stats.reviews_7d}</div>
          <div className="muted small">近 7 天复习次数</div>
        </div>
        <div className="card stat-card">
          <div className="stat-num">{stats.completed_days_30d}</div>
          <div className="muted small">近 30 天完成天数</div>
        </div>
      </div>

      <div className="card">
        <div className="goal-label">周测总分趋势（满分 20，虚线为通过线 14）</div>
        {results.length === 0 ? (
          <p className="muted small">还没有周测记录，周日测一次后这里会出现柱子。</p>
        ) : (
          <div className="chart">
            <div className="chart-line" style={{ bottom: `${(14 / 20) * 100}%` }}>
              <span>14</span>
            </div>
            <div className="chart-bars">
              {results.map((r) => (
                <div key={r.id} className="chart-col" title={`第 ${r.week_no} 周 · ${r.total} 分 · ${r.verdict}`}>
                  <div className="chart-val">{r.total}</div>
                  <div
                    className={`chart-bar tone-${verdictTone(r.verdict)}`}
                    style={{ height: `${(r.total / 20) * 100}%` }}
                  />
                  <div className="chart-label">W{r.week_no}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <div className="goal-label">周测记录</div>
        {results.length === 0 ? (
          <p className="muted small">暂无记录。</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>周</th>
                  <th>日期</th>
                  <th>模块</th>
                  <th>听</th>
                  <th>说</th>
                  <th>记</th>
                  <th>用</th>
                  <th>总分</th>
                  <th>结论</th>
                </tr>
              </thead>
              <tbody>
                {[...results].reverse().map((r) => (
                  <tr key={r.id}>
                    <td>{r.week_no}</td>
                    <td>{shortDate(r.date)}</td>
                    <td>{r.module_code ?? '-'}</td>
                    <td>{r.listen_score}</td>
                    <td>{r.speak_score}</td>
                    <td>{r.recall_score}</td>
                    <td>{r.use_score}</td>
                    <td className="strong">{r.total}</td>
                    <td>
                      <span className={`chip chip-${verdictTone(r.verdict)}`}>{r.verdict}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card">
        <div className="goal-label">周测口语录音（同一题跨周对比）</div>
        {recordings.length === 0 ? (
          <p className="muted small">还没有周测录音。周测“说”这一步录音后会自动保存。</p>
        ) : (
          <div className="rec-list">
            {recordings.map((rec) => (
              <div key={rec.id} className="rec-item">
                <div className="rec-meta">
                  <span className="chip">
                    W{rec.week_no} · {rec.module_code ?? '-'}
                  </span>
                  <span className="muted small">
                    {rec.date} · {Math.round(rec.duration_sec)}s
                  </span>
                </div>
                <audio className="audio" controls preload="none" src={rec.url} />
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <div className="goal-label">累计</div>
        <div className="muted small">
          总复习 {stats.total_reviews} 次 · 已完成模块 {stats.modules_done} 个 · 录音 {stats.recordings_count} 条 · 收件箱待处理 {stats.inbox_open} 条
        </div>
      </div>
    </div>
  )
}
