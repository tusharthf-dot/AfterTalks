import TrendSparkline from './TrendSparkline.jsx'

const DIMENSIONS = [
  { key: 'Confidence', color: 'var(--dim-confidence)' },
  { key: 'Persuasiveness', color: 'var(--dim-persuasiveness)' },
  { key: 'Structure', color: 'var(--dim-structure)' },
  { key: 'Empathy', color: 'var(--dim-empathy)' },
]

function formatDelta(value) {
  if (value === null || value === undefined) return null
  const sign = value > 0 ? '+' : ''
  return `${sign}${value}`
}

export default function SessionHistory({ sessions }) {
  if (sessions.length === 0) {
    return (
      <div className="panel">
        <p className="panel__eyebrow">Session log</p>
        <p className="empty-state">Your first analyzed exchange will show up here.</p>
      </div>
    )
  }

  const latest = sessions[sessions.length - 1]
  const latestTrend = latest.Trend

  return (
    <div className="panel">
      <p className="panel__eyebrow">Session log · {sessions.length} total</p>

      {latestTrend && (
        <div style={{ marginBottom: 18 }}>
          <p className="panel__title" style={{ fontSize: 14, marginBottom: 10 }}>
            Trend (first 5 vs. last 5)
          </p>
          {DIMENSIONS.map(({ key, color }) => {
            const delta = latestTrend[key]
            const values = sessions.map((s) => s[key])
            return (
              <div className="trend-row" key={key}>
                <span>{key}</span>
                <TrendSparkline values={values} color={color} />
                <span
                  className={
                    delta > 0 ? 'trend-row__delta--up' : delta < 0 ? 'trend-row__delta--down' : ''
                  }
                >
                  {formatDelta(delta) ?? '—'}
                </span>
              </div>
            )
          })}
        </div>
      )}

      <div className="history-list">
        {[...sessions].reverse().map((s, idx) => (
          <div className="history-item" key={s.id ?? idx}>
            <div className="history-item__index">#{sessions.length - idx}</div>
            <p className="history-item__situation">{s.Situation}</p>
            <div className="history-item__meta">
              <span>Clarity {s.Clarity}</span>
              <span>·</span>
              <span>{s.Label}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
