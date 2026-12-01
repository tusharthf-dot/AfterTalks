const DIMENSIONS = [
  { key: 'Confidence', color: 'var(--dim-confidence)' },
  { key: 'Persuasiveness', color: 'var(--dim-persuasiveness)' },
  { key: 'Structure', color: 'var(--dim-structure)' },
  { key: 'Empathy', color: 'var(--dim-empathy)' },
]

/**
 * Displays the deterministic clarity score alongside the four LLM-scored
 * dimensions as a compact stat-line, echoing an after-action review board
 * rather than a generic progress-bar dashboard.
 */
export default function ScoreBoard({ clarity, label, dimensionScores }) {
  return (
    <div className="scoreboard">
      <div className="clarity-badge">
        <span className="clarity-badge__value">{clarity}</span>
        <span className="clarity-badge__label">Clarity · {label}</span>
      </div>
      {DIMENSIONS.map(({ key, color }) => {
        const value = dimensionScores?.[key]
        return (
          <div className="dim-chip" key={key}>
            <span className="dim-chip__dot" style={{ background: color }} />
            <span className="dim-chip__name">{key}</span>
            <span className="dim-chip__value">{value ?? '—'}</span>
          </div>
        )
      })}
    </div>
  )
}
