"""Central configuration for the Coach application.

Everything that might reasonably be tuned — model names, chunking parameters,
retrieval depth, file locations — lives here so it can be changed in one place
and injected into the components that need it, rather than being scattered as
magic numbers through the codebase.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Repository root (two levels up from this file: coach/config.py -> repo root).
ROOT_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class RagConfig:
    """Parameters that control how the corpus is chunked, embedded, and searched."""

    books_dir: Path = ROOT_DIR / "data" / "books"
    cache_dir: Path = ROOT_DIR / ".cache"

    # Sentence-aware chunking. Sizes are in characters; a chunk is grown by whole
    # sentences until adding the next sentence would exceed `max_chunk_chars`.
    max_chunk_chars: int = 900
    min_chunk_chars: int = 200
    # Number of trailing sentences from the previous chunk to repeat at the start
    # of the next one, so meaning that straddles a boundary is not lost.
    overlap_sentences: int = 1

    embedding_model: str = "all-MiniLM-L6-v2"
    top_k: int = 4

    # ChromaDB connection. Defaults match the docker-compose service; override
    # via env vars for local dev against a differently-configured instance.
    chroma_host: str = field(default_factory=lambda: os.getenv("CHROMA_HOST", "localhost"))
    chroma_port: int = field(default_factory=lambda: int(os.getenv("CHROMA_PORT", "8000")))
    chroma_collection: str = field(default_factory=lambda: os.getenv("CHROMA_COLLECTION", "coach_corpus"))


@dataclass(frozen=True)
class DbConfig:
    """Postgres connection settings."""

    url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://coach:coach_dev_password@localhost:5432/coach_db",
        )
    )


@dataclass(frozen=True)
class LlmConfig:
    """Parameters for the Groq chat completion calls."""

    model: str = "llama-3.3-70b-versatile"
    api_key_env: str = "GROQ_API_KEY"
    # Deterministic scoring wants temperature 0; generative coaching can be warmer.
    scoring_temperature: float = 0.0
    generation_temperature: float = 0.4


@dataclass(frozen=True)
class CoachConfig:
    """Application-level thresholds and sub-configs. Sessions persist to Postgres."""

    # A response must clear both gates before it is worth analysing.
    min_words_for_analysis: int = 10
    min_clarity_for_analysis: float = 50.0

    # Trend analysis compares the first and last N sessions, and only once there
    # are enough sessions for the comparison to mean anything.
    trend_window: int = 5
    trend_min_sessions: int = 10
    dimensions: tuple[str, ...] = ("Confidence", "Persuasiveness", "Structure", "Empathy")

    rag: RagConfig = field(default_factory=RagConfig)
    llm: LlmConfig = field(default_factory=LlmConfig)
    db: DbConfig = field(default_factory=DbConfig)


# A ready-to-use default instance. Components accept a config argument so tests
# can pass their own, but application code can import this when it just needs
# sensible defaults.
DEFAULT_CONFIG = CoachConfig()
