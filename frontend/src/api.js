const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8080'

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail || detail
    } catch {
      // response wasn't JSON — fall back to statusText
    }
    throw new Error(`${res.status}: ${detail}`)
  }
  return res.json()
}

export function fetchScore(situation, response) {
  return request('/score', {
    method: 'POST',
    body: JSON.stringify({ situation, response }),
  })
}

export function fetchAdvice(situation, response, reflection) {
  return request('/advice', {
    method: 'POST',
    body: JSON.stringify({ situation, response, reflection }),
  })
}

export function fetchSessions() {
  return request('/sessions')
}

export function fetchHealth() {
  return request('/health')
}
