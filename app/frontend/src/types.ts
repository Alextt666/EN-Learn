export interface User {
  id: number
  username: string
  is_admin: number
  created_at?: string
  modules_done?: number
  reviews?: number
}

export interface Module {
  id: number
  code: string
  domain: string
  title: string
  goal: string
  week_no: number
  status: 'planned' | 'active' | 'done' | string
  material_title: string
  material_url: string
  material_note: string
  material_text: string
  material_audio: string
  quiz: { q: string; a: string }[]
  speaking_prompt: string
  writing_prompt: string
  roleplay_prompt: string
  chunk_count?: number
  learned_count?: number
}

export interface Chunk {
  id: number
  module_id: number
  position: number
  en: string
  zh: string
  tip: string
  due?: string
  interval_days?: number
  ease?: number
  reps?: number
  lapses?: number
  last_review?: string | null
  leech?: number
}

export interface DailyLog {
  date: string
  listen: number
  chunks: number
  shadow: number
  speak: number
  completed: number
}

export interface TodayData {
  date: string
  log: DailyLog
  module: Module | null
  due_count: number
  streak: number
}

export interface ReviewCard {
  chunk_id: number
  en: string
  zh: string
  tip: string
  module_id: number
  module_code: string
  module_title: string
  due: string
  interval_days: number
  ease: number
  reps: number
  lapses: number
  last_review: string | null
  previews: string[]
}

export interface WeeklyResult {
  id: number
  week_no: number
  module_id: number
  date: string
  listen_score: number
  speak_fluency: number
  speak_chunks: number
  speak_clarity: number
  speak_completeness: number
  speak_score: number
  recall_score: number
  use_score: number
  total: number
  verdict: string
  action: string
  action_text?: string
  notes: string
  recording_id: number | null
  module_code?: string
  module_title?: string
}

export interface Recording {
  id: number
  kind: string
  module_id: number | null
  week_no: number | null
  date: string
  filename: string
  mime: string
  duration_sec: number
  created_at: string
  url?: string
  module_code?: string
  module_title?: string
}

export interface InboxItem {
  id: number
  content: string
  converted: number
  created_at: string
}

export interface RecallChunk {
  id: number
  en: string
  zh: string
}

export interface WeeklyCurrent {
  module: Module | null
  week_no?: number
  recall_chunks?: RecallChunk[]
  existing?: WeeklyResult | null
  speaking_history?: { id: number; week_no: number; date: string; total: number; speak_score: number; recording_id: number }[]
  next_module?: { id: number; code: string; title: string; week_no: number } | null
}

export interface ProgressData {
  results: WeeklyResult[]
  stats: {
    streak: number
    active_cards: number
    due_count: number
    total_reviews: number
    reviews_7d: number
    completed_days_30d: number
    recordings_count: number
    modules_done: number
    inbox_open: number
    active_module: { id: number; code: string; title: string; week_no: number } | null
  }
}
