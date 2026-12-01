import { useState } from 'react'

/**
 * Takes the user's own reflection after sitting with the Socratic questions.
 * This is the input that lets the advice step evaluate the reflection itself
 * for blind spots, not just re-score the original response.
 */
export default function ReflectionForm({ onSubmit, isLoading }) {
  const [reflection, setReflection] = useState('')
  const canSubmit = reflection.trim().length > 0 && !isLoading

  function handleSubmit(e) {
    e.preventDefault()
    if (!canSubmit) return
    onSubmit(reflection.trim())
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="field">
        <label htmlFor="reflection">Sit with those for a moment. What do you notice?</label>
        <textarea
          id="reflection"
          rows={3}
          placeholder="I think I was more frustrated about missing my own deadline than about theirs…"
          value={reflection}
          onChange={(e) => setReflection(e.target.value)}
        />
      </div>
      <button type="submit" className="btn btn--primary" disabled={!canSubmit}>
        {isLoading ? (
          <>
            <span className="spinner" />
            Writing coaching notes…
          </>
        ) : (
          'Get coaching'
        )}
      </button>
    </form>
  )
}
