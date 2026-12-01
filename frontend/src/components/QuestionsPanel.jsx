import AnnotationCard from './AnnotationCard.jsx'

/**
 * The model returns questions as newline-separated sentences; each becomes
 * its own pinned note rather than one long block, since these are meant to be
 * sat with individually, not read as a paragraph.
 */
export default function QuestionsPanel({ questions }) {
  const items = (questions || '')
    .split('\n')
    .map((q) => q.trim())
    .filter(Boolean)

  if (items.length === 0) return null

  return (
    <div className="annotation-stack">
      {items.map((q, i) => (
        <AnnotationCard label={`Margin note ${i + 1}`} key={i}>
          <p className="annotation-card__body">{q}</p>
        </AnnotationCard>
      ))}
    </div>
  )
}
