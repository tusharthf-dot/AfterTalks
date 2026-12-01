import { useEffect, useState } from 'react'
import { fetchAdvice, fetchScore, fetchSessions } from './api.js'
import SituationForm from './components/SituationForm.jsx'
import ScoreBoard from './components/ScoreBoard.jsx'
import QuestionsPanel from './components/QuestionsPanel.jsx'
import ReflectionForm from './components/ReflectionForm.jsx'
import AdvicePanel from './components/AdvicePanel.jsx'
import SessionHistory from './components/SessionHistory.jsx'

// The flow is a small linear state machine: each step's data becomes
// available to the next, and nothing is skippable — you can't get advice
// without a reflection, and can't reflect without seeing your scores first.
const STEP = { ENTRY: 'entry', SCORED: 'scored', ADVISED: 'advised' }

export default function App() {
  const [step, setStep] = useState(STEP.ENTRY)
  const [situation, setSituation] = useState('')
  const [response, setResponse] = useState('')
  const [scoreResult, setScoreResult] = useState(null)
  const [adviceResult, setAdviceResult] = useState(null)
  const [sessions, setSessions] = useState([])
  const [loadingStep, setLoadingStep] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    loadSessions()
  }, [])

  async function loadSessions() {
    try {
      const data = await fetchSessions()
      setSessions(data)
    } catch (err) {
      // History is a nice-to-have; a failed fetch here shouldn't block the
      // main flow, so this is logged rather than surfaced as a blocking error.
      console.error('Failed to load session history:', err)
    }
  }

  async function handleAnalyze(situationText, responseText) {
    setError(null)
    setLoadingStep('score')
    try {
      const result = await fetchScore(situationText, responseText)
      setSituation(situationText)
      setResponse(responseText)
      setScoreResult(result)
      setStep(STEP.SCORED)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingStep(null)
    }
  }

  async function handleReflect(reflectionText) {
    setError(null)
    setLoadingStep('advice')
    try {
      const result = await fetchAdvice(situation, response, reflectionText)
      setAdviceResult(result)
      setStep(STEP.ADVISED)
      await loadSessions()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingStep(null)
    }
  }

  function handleReset() {
    setStep(STEP.ENTRY)
    setSituation('')
    setResponse('')
    setScoreResult(null)
    setAdviceResult(null)
    setError(null)
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <div>
          <div className="site-header__brand">
            <span className="site-header__mark">§</span>
            <h1 className="site-header__title">AfterTalks</h1>
          </div>
          <p className="site-header__tagline">
            Review the conversation after the talk — grounded coaching for what you'd say differently.
          </p>
        </div>
        {step !== STEP.ENTRY && (
          <button className="btn btn--ghost" onClick={handleReset}>
            + New reflection
          </button>
        )}
      </header>

      <div className="layout">
        <main>
          <div className="panel">
            <p className="panel__eyebrow">Step 1</p>
            <p className="panel__title">What happened, and what you said</p>
            {step === STEP.ENTRY ? (
              <SituationForm onSubmit={handleAnalyze} isLoading={loadingStep === 'score'} />
            ) : (
              <div>
                <p className="hint-text" style={{ marginBottom: 4 }}>Situation</p>
                <p style={{ fontFamily: 'var(--font-serif)', marginTop: 0 }}>{situation}</p>
                <p className="hint-text" style={{ marginBottom: 4 }}>Response</p>
                <p style={{ fontFamily: 'var(--font-serif)', marginTop: 0 }}>{response}</p>
              </div>
            )}
          </div>

          {error && <p className="error-text">{error}</p>}

          {scoreResult && (
            <>
              <div className="step-divider">Step 2 · Scorecard</div>
              <div className="panel">
                <ScoreBoard
                  clarity={scoreResult.clarity}
                  label={scoreResult.label}
                  dimensionScores={scoreResult.dimension_scores}
                />
              </div>

              <div className="step-divider">Margin notes · reflect before you respond</div>
              <QuestionsPanel questions={scoreResult.questions} />
            </>
          )}

          {step === STEP.SCORED && (
            <>
              <div className="step-divider">Step 3 · Your reflection</div>
              <div className="panel">
                <ReflectionForm onSubmit={handleReflect} isLoading={loadingStep === 'advice'} />
              </div>
            </>
          )}

          {adviceResult && (
            <>
              <div className="step-divider">Coaching notes</div>
              <AdvicePanel advice={adviceResult.advice} />
            </>
          )}
        </main>

        <aside>
          <SessionHistory sessions={sessions} />
        </aside>
      </div>
    </div>
  )
}
