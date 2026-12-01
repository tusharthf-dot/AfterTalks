"""FastAPI service exposing the coaching pipeline.

Run from the repository root with:  uvicorn app.api:app --reload

On startup this: creates the Postgres tables if they don't exist, connects to
Chroma, and — if the Chroma collection is still empty — runs the corpus
ingestion inline before serving. That makes `docker-compose up` a genuine
one-command bring-up: fresh Postgres and fresh Chroma volumes still result in a
working API, at the cost of a slower first startup while the corpus embeds.
Subsequent restarts skip ingestion because the collection already has data.

Endpoints:
  POST /score    -> clarity, dimension scores, and Socratic questions
  POST /advice   -> grounded advice; persists the full session to Postgres
  GET  /sessions -> all saved sessions, oldest first
  GET  /health   -> liveness/readiness probe for Docker/orchestration
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from coach.coaching.advice import generate_advice
from coach.coaching.clarity import clarity_score
from coach.coaching.questions import generate_questions
from coach.coaching.scoring import score_dimensions
from coach.coaching.trend import compute_trend
from coach.config import DEFAULT_CONFIG
from coach.db.repository import append_session, build_session, load_sessions, update_trend
from coach.db.session import init_db
from coach.llm import LlmClient
from coach.rag.retriever import build_retriever, ingest_corpus

config = DEFAULT_CONFIG

# Shared, process-wide resources. Populated at startup so the retriever
# connection and the LLM client are built exactly once, not per request.
resources: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    resources["llm"] = LlmClient(config.llm)

    retriever = build_retriever(config.rag)
    if retriever.store.count() == 0:
        print("Chroma collection is empty — running corpus ingestion before serving...")
        ingest_corpus(config.rag)
        print("Ingestion complete.")
    resources["retriever"] = retriever

    yield
    resources.clear()


app = FastAPI(title="Coach", lifespan=lifespan)

# Local dev defaults for Vite; the frontend's own origin is added via
# CORS_ORIGINS in docker-compose so this isn't hard-coded to one deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ScoreRequest(BaseModel):
    situation: str
    response: str


class ScoreResponse(BaseModel):
    clarity: float
    label: str
    dimension_scores: dict[str, int | None]
    questions: str


class AdviceRequest(BaseModel):
    situation: str
    response: str
    reflection: str


class AdviceResponse(BaseModel):
    advice: str
    session_id: int


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "corpus_chunks": resources["retriever"].store.count()}


@app.post("/score", response_model=ScoreResponse)
def score(request: ScoreRequest) -> ScoreResponse:
    clarity, label = clarity_score(request.response)
    dimension_scores = score_dimensions(request.situation, request.response, resources["llm"], config)
    questions = generate_questions(
        request.situation, request.response, resources["retriever"], resources["llm"], config
    )
    return ScoreResponse(
        clarity=clarity, label=label, dimension_scores=dimension_scores, questions=questions
    )


@app.post("/advice", response_model=AdviceResponse)
def advice(request: AdviceRequest) -> AdviceResponse:
    # Recompute everything server-side so the persisted session is internally
    # consistent and independent of what the client chooses to send.
    clarity, label = clarity_score(request.response)
    dimension_scores = score_dimensions(request.situation, request.response, resources["llm"], config)
    questions = generate_questions(
        request.situation, request.response, resources["retriever"], resources["llm"], config
    )
    advice_text = generate_advice(
        request.situation, request.response, request.reflection,
        resources["retriever"], resources["llm"], config,
    )

    session = build_session(
        situation=request.situation,
        response=request.response,
        questions=questions,
        reflection=request.reflection,
        clarity=clarity,
        label=label,
        advice=advice_text,
        dimension_scores=dimension_scores,
    )
    saved = append_session(session)

    all_sessions = load_sessions()
    trend = compute_trend(all_sessions, config)
    update_trend(saved["id"], trend)

    return AdviceResponse(advice=advice_text, session_id=saved["id"])


@app.get("/sessions")
def get_sessions() -> list[dict]:
    return load_sessions()
