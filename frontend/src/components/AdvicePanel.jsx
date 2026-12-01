import AnnotationCard from './AnnotationCard.jsx'

const SECTION_ORDER = ['Diagnosis', 'Better Response', 'Applicable Principle']

/**
 * The backend prompt asks the model for a fixed three-part structure
 * ("Diagnosis:", "Better Response:", "Applicable Principle:"). This parses
 * that back apart so each part gets its own annotation card instead of one
 * long undifferentiated block of prose.
 */
function parseAdvice(text) {
  const sections = {}
  const pattern = /(Diagnosis|Better Response|Applicable Principle):\s*/g
  const matches = [...(text || '').matchAll(pattern)]

  if (matches.length === 0) {
    return { Diagnosis: text || '' }
  }

  matches.forEach((match, i) => {
    const key = match[1]
    const start = match.index + match[0].length
    const end = i + 1 < matches.length ? matches[i + 1].index : text.length
    sections[key] = text.slice(start, end).trim()
  })
  return sections
}

export default function AdvicePanel({ advice }) {
  const sections = parseAdvice(advice)
  const orderedKeys = SECTION_ORDER.filter((k) => sections[k])

  return (
    <div className="annotation-stack">
      {orderedKeys.map((key) => (
        <AnnotationCard label={key} key={key}>
          <p className="annotation-card__body">{sections[key]}</p>
        </AnnotationCard>
      ))}
    </div>
  )
}
