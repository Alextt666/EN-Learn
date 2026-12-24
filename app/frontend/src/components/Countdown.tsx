import { useEffect, useRef, useState } from 'react'
import { fmtTime } from '../lib'

interface Props {
  seconds: number
  onDone?: () => void
  autoStart?: boolean
}

export default function Countdown({ seconds, onDone, autoStart = false }: Props) {
  const [left, setLeft] = useState(seconds)
  const [running, setRunning] = useState(autoStart)
  const doneRef = useRef(onDone)
  doneRef.current = onDone

  useEffect(() => {
    setLeft(seconds)
    setRunning(autoStart)
  }, [seconds, autoStart])

  useEffect(() => {
    if (!running) return
    const id = window.setInterval(() => {
      setLeft((l) => {
        if (l <= 1) {
          window.clearInterval(id)
          setRunning(false)
          doneRef.current?.()
          return 0
        }
        return l - 1
      })
    }, 1000)
    return () => window.clearInterval(id)
  }, [running])

  return (
    <div className="timer">
      <span className={`timer-clock ${left === 0 ? 'done' : ''}`}>{fmtTime(left)}</span>
      {left > 0 ? (
        <button className="btn btn-soft btn-sm" onClick={() => setRunning((r) => !r)}>
          {running ? '暂停' : '开始计时'}
        </button>
      ) : (
        <span className="chip chip-green">时间到 ✓</span>
      )}
      <button
        className="btn btn-ghost btn-sm"
        onClick={() => {
          setRunning(false)
          setLeft(seconds)
        }}
      >
        重置
      </button>
    </div>
  )
}
