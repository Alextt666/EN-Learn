export type ThemeMode = 'light' | 'dark' | 'system'
export type ResolvedTheme = 'light' | 'dark'

const KEY = 'speak10-theme'
const DARK_META = '#0e1110'
const LIGHT_META = '#f4f5f0'

export function getStoredMode(): ThemeMode {
  try {
    const v = localStorage.getItem(KEY)
    if (v === 'light' || v === 'dark' || v === 'system') return v
  } catch {
    // storage unavailable
  }
  return 'system'
}

export function resolveMode(mode: ThemeMode): ResolvedTheme {
  if (mode === 'system') {
    return typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light'
  }
  return mode
}

export function applyMode(mode: ThemeMode): ResolvedTheme {
  const resolved = resolveMode(mode)
  const root = document.documentElement
  root.classList.toggle('dark', resolved === 'dark')
  root.style.colorScheme = resolved
  document.querySelectorAll('meta[name="theme-color"]').forEach((m) => {
    m.setAttribute('content', resolved === 'dark' ? DARK_META : LIGHT_META)
  })
  return resolved
}

export function saveMode(mode: ThemeMode): void {
  try {
    localStorage.setItem(KEY, mode)
  } catch {
    // ignore
  }
}
