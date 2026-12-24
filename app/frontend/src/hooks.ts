import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import type { Recording } from './types'

// ------------------------------------------------------------------ TTS ----

let cachedVoices: SpeechSynthesisVoice[] = []

function refreshVoices() {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    cachedVoices = window.speechSynthesis.getVoices()
  }
}

if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
  refreshVoices()
  window.speechSynthesis.addEventListener?.('voiceschanged', refreshVoices)
}

export function speak(text: string, rate = 0.95) {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return
  stopAudio()
  const synth = window.speechSynthesis
  if (!cachedVoices.length) refreshVoices()
  synth.cancel()
  const utter = new SpeechSynthesisUtterance(text.replace(/_{2,}/g, 'blank'))
  const en = cachedVoices.filter((v) => v.lang.toLowerCase().startsWith('en'))
  const voice =
    en.find((v) => v.lang === 'en-US' && /google|samantha|aria|jenny|zira|natural/i.test(v.name)) ||
    en.find((v) => v.lang === 'en-US') ||
    en[0]
  if (voice) {
    utter.voice = voice
    utter.lang = voice.lang
  } else {
    utter.lang = 'en-US'
  }
  utter.rate = rate
  synth.speak(utter)
}

// Server-side TTS (edge-tts) with browser TTS as fallback.
let currentAudio: HTMLAudioElement | null = null

export function stopAudio() {
  if (currentAudio) {
    currentAudio.pause()
    currentAudio = null
  }
}

export function speakChunk(chunkId: number, fallbackText: string) {
  if (typeof window === 'undefined') return
  stopAudio()
  window.speechSynthesis?.cancel()
  const audio = new Audio(`/api/chunks/${chunkId}/audio`)
  currentAudio = audio
  audio.onended = () => {
    if (currentAudio === audio) currentAudio = null
  }
  audio.play().catch(() => {
    if (currentAudio === audio) currentAudio = null
    // 502 / network error → fall back to the browser voice
    if (audio.error) speak(fallbackText)
  })
}

// ------------------------------------------------------------- recorder ----

export interface Recorder {
  recording: boolean
  seconds: number
  blob: Blob | null
  url: string | null
  error: string | null
  start: () => Promise<void>
  stop: () => void
  reset: () => void
  upload: (kind: string, opts?: { moduleId?: number | null; weekNo?: number | null }) => Promise<Recording>
}

export function useRecorder(): Recorder {
  const [recording, setRecording] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [blob, setBlob] = useState<Blob | null>(null)
  const [url, setUrl] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mediaRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const partsRef = useRef<Blob[]>([])
  const tickRef = useRef<number | null>(null)
  const startedAtRef = useRef(0)
  const durationRef = useRef(0)
  const urlRef = useRef<string | null>(null)

  const clearTick = () => {
    if (tickRef.current) {
      window.clearInterval(tickRef.current)
      tickRef.current = null
    }
  }
  const stopStream = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
  }

  useEffect(() => {
    return () => {
      clearTick()
      stopStream()
      if (urlRef.current) URL.revokeObjectURL(urlRef.current)
    }
  }, [])

  const start = useCallback(async () => {
    setError(null)
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('当前浏览器不支持录音（需要 HTTPS 或 localhost）')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
      const mime =
        ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'].find((m) =>
          MediaRecorder.isTypeSupported(m),
        ) || ''
      const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined)
      mediaRef.current = rec
      partsRef.current = []
      rec.ondataavailable = (e) => {
        if (e.data.size > 0) partsRef.current.push(e.data)
      }
      rec.onstop = () => {
        clearTick()
        stopStream()
        durationRef.current = Math.max(1, Math.round((Date.now() - startedAtRef.current) / 1000))
        const type = rec.mimeType || 'audio/webm'
        const b = new Blob(partsRef.current, { type })
        if (urlRef.current) URL.revokeObjectURL(urlRef.current)
        const u = URL.createObjectURL(b)
        urlRef.current = u
        setBlob(b)
        setUrl(u)
        setSeconds(durationRef.current)
        setRecording(false)
      }
      if (urlRef.current) {
        URL.revokeObjectURL(urlRef.current)
        urlRef.current = null
      }
      setBlob(null)
      setUrl(null)
      setSeconds(0)
      startedAtRef.current = Date.now()
      rec.start()
      setRecording(true)
      tickRef.current = window.setInterval(() => {
        setSeconds((Date.now() - startedAtRef.current) / 1000)
      }, 200)
    } catch {
      setError('无法访问麦克风，请检查浏览器权限')
      stopStream()
    }
  }, [])

  const stop = useCallback(() => {
    const rec = mediaRef.current
    if (rec && rec.state !== 'inactive') rec.stop()
  }, [])

  const reset = useCallback(() => {
    stop()
    setBlob(null)
    setSeconds(0)
    if (urlRef.current) {
      URL.revokeObjectURL(urlRef.current)
      urlRef.current = null
    }
    setUrl(null)
  }, [stop])

  const upload = useCallback(
    async (kind: string, opts?: { moduleId?: number | null; weekNo?: number | null }) => {
      if (!blob) throw new Error('没有可上传的录音')
      const form = new FormData()
      const ext = blob.type.includes('mp4') ? 'm4a' : blob.type.includes('ogg') ? 'ogg' : 'webm'
      form.append('file', blob, `recording.${ext}`)
      form.append('kind', kind)
      if (opts?.moduleId != null) form.append('module_id', String(opts.moduleId))
      if (opts?.weekNo != null) form.append('week_no', String(opts.weekNo))
      form.append('duration_sec', String(durationRef.current || Math.round(seconds)))
      const res = await api<{ recording: Recording }>('/recordings', { method: 'POST', body: form })
      return res.recording
    },
    [blob, seconds],
  )

  return { recording, seconds, blob, url, error, start, stop, reset, upload }
}
