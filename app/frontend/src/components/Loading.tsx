export function Spinner({ size = 22 }: { size?: number }) {
  return <span className="spinner" style={{ width: size, height: size }} aria-hidden="true" />
}

export default function Loading({
  label = '加载中…',
  minHeight = 220,
}: {
  label?: string
  minHeight?: number
}) {
  return (
    <div className="loading-center" style={{ minHeight }} role="status" aria-live="polite">
      <Spinner />
      <span className="muted small">{label}</span>
    </div>
  )
}

export function LoadingOverlay({
  show,
  label = '加载中…',
}: {
  show: boolean
  label?: string
}) {
  if (!show) return null
  return (
    <div className="loading-overlay" role="status" aria-live="polite">
      <div className="loading-overlay-card">
        <Spinner size={26} />
        <span className="muted small">{label}</span>
      </div>
    </div>
  )
}
