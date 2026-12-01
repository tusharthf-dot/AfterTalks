/**
 * The signature element of AfterTalks: coaching content rendered as a pinned,
 * slightly-tilted parchment note in the margin of your transcript. Used for
 * Socratic questions and for each section of the coaching advice.
 */
export default function AnnotationCard({ label, children }) {
  return (
    <div className="annotation-card">
      {label && <p className="annotation-card__label">{label}</p>}
      {children}
    </div>
  )
}
