export const ACTION_TEXT: Record<string, string> = {
  advance: '进入下一模块（可启用加量包）',
  retry: '同主题再练一周，换一段材料，不换模块',
  reset: '退回上一模块，语块减半，只做保底 2 分钟',
}

export function verdictTone(verdict: string): string {
  if (verdict === '优秀' || verdict === '通过') return 'green'
  if (verdict === '未通过') return 'amber'
  return 'red'
}

export function fmtTime(sec: number): string {
  const s = Math.max(0, Math.floor(sec))
  const mm = String(Math.floor(s / 60)).padStart(2, '0')
  const ss = String(s % 60).padStart(2, '0')
  return `${mm}:${ss}`
}

export function shortDate(iso: string): string {
  return iso.slice(5, 10)
}

const STOP = new Set([
  'the', 'and', 'for', 'that', 'this', 'with', 'have', 'you', 'your', 'are', 'was', 'were',
  'will', 'can', 'could', 'would', 'should', 'what', 'when', 'where', 'which', 'how', 'about',
  'from', 'they', 'them', 'their', 'there', 'here', 'just', 'like', 'into', 'over', 'some',
  'more', 'very', 'really', 'need', 'want', 'make', 'take', 'get', 'got', 'one', 'two', 'our',
  'out', 'not', 'but', 'all', 'any', 'its', 'its', 'im', 'were', 'thats', 'lets', 'please',
  'right', 'now', 'still', 'been', 'being', 'does', 'did', 'done', 'has', 'had', 'isnt', 'dont',
  'doesnt', 'didnt', 'wont', 'cant', 'couldnt', 'wouldnt', 'shouldnt', 'an', 'to', 'of', 'in',
  'on', 'at', 'by', 'be', 'is', 'it', 'as', 'or', 'if', 'so', 'no', 'do', 'we', 'he', 'she',
  'his', 'her', 'him', 'my', 'me', 'us', 'up', 'down', 'off', 'than', 'then', 'too', 'also',
  'may', 'might', 'must', 'shall', 'am', 'well', 'bit', 'tell', 'something', 'anything', 'going',
  'go', 'goes', 'ill', 'id', 'ive', 'youll', 'well', 'wed', 'weve', 'theyll', 'theres', 'heres',
  'whats', 'hows', 'much', 'many', 'other', 'same', 'such', 'own', 'only', 'both', 'each',
])

export function keywords(text: string): string[] {
  return text
    .toLowerCase()
    .replace(/[^a-z\s]/g, ' ')
    .split(/\s+/)
    .filter((w) => w.length > 3 && !STOP.has(w))
}

export function detectUsed<T extends { en: string }>(answer: string, chunks: T[]): T[] {
  const ans = new Set(keywords(answer))
  if (!ans.size) return []
  return chunks.filter((c) => {
    const ks = keywords(c.en)
    if (!ks.length) return false
    const hit = ks.filter((k) => ans.has(k)).length
    return hit >= Math.min(2, ks.length)
  })
}
