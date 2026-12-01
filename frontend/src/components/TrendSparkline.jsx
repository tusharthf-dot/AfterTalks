const WIDTH = 96
const HEIGHT = 24
const PADDING = 3

/**
 * A small inline line chart, no charting library — this is a decorative-but-
 * informative sparkline over at most a handful of points, which doesn't
 * justify pulling in a dependency the resume doesn't already claim.
 */
export default function TrendSparkline({ values, color }) {
  const points = values
    .map((v, i) => (v === null || v === undefined ? null : { i, v }))
    .filter(Boolean)

  if (points.length < 2) {
    return <span className="hint-text" style={{ fontSize: 11 }}>not enough data yet</span>
  }

  const xs = points.map((p) => p.i)
  const ys = points.map((p) => p.v)
  const minX = Math.min(...xs)
  const maxX = Math.max(...xs)
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)
  const rangeX = maxX - minX || 1
  const rangeY = maxY - minY || 1

  const scaleX = (x) => PADDING + ((x - minX) / rangeX) * (WIDTH - PADDING * 2)
  const scaleY = (y) => HEIGHT - PADDING - ((y - minY) / rangeY) * (HEIGHT - PADDING * 2)

  const path = points.map((p, idx) => `${idx === 0 ? 'M' : 'L'}${scaleX(p.i)},${scaleY(p.v)}`).join(' ')
  const last = points[points.length - 1]

  return (
    <svg width={WIDTH} height={HEIGHT} viewBox={`0 0 ${WIDTH} ${HEIGHT}`} aria-hidden="true">
      <path d={path} fill="none" stroke={color} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={scaleX(last.i)} cy={scaleY(last.v)} r="2.2" fill={color} />
    </svg>
  )
}
