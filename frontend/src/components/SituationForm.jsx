import { useState } from 'react'

/**
 * The opening of the transcript: what happened, and what you said. Kept as a
 * single form so the "situation" and "response" always travel together, the
 * way they do in every downstream prompt.
 */
export default function SituationForm({ onSubmit, isLoading }) {
  const [situation, setSituation] = useState('')
  const [response, setResponse] = useState('')

  const canSubmit = situation.trim().length > 0 && response.trim().length > 0 && !isLoading

  function handleSubmit(e) {
    e.preventDefault()
    if (!canSubmit) return
    onSubmit(situation.trim(), response.trim())
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="field">
        <label htmlFor="situation">What happened</label>
        <textarea
          id="situation"
          rows={3}
          placeholder="A teammate missed a deadline and I called them out in the group chat…"
          value={situation}
          onChange={(e) => setSituation(e.target.value)}
        />
      </div>
      <div className="field">
        <label htmlFor="response">What you actually said</label>
        <textarea
          id="response"
          rows={3}
          placeholder="You always do this — it's honestly getting embarrassing for the team."
          value={response}
          onChange={(e) => setResponse(e.target.value)}
        />
      </div>
      <button type="submit" className="btn btn--primary" disabled={!canSubmit}>
        {isLoading ? (
          <>
            <span className="spinner" />
            Analyzing…
          </>
        ) : (
          'Analyze this exchange'
        )}
      </button>
    </form>
  )
}
