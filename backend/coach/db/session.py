"""Database engine and session management.

The engine is created once at import time from ``DEFAULT_CONFIG.db.url`` — cheap,
since it doesn't connect until a session actually does work. ``SessionLocal`` is
the session factory the rest of the app uses via ``session_scope()``, which
commits on success and rolls back on any exception, so callers never have to
remember to do that themselves.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from coach.config import DEFAULT_CONFIG
from coach.db.models import Base

engine = create_engine(DEFAULT_CONFIG.db.url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db() -> None:
    """Create all tables that don't already exist. Safe to call on every startup."""
    Base.metadata.create_all(bind=engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional scope: commit on success, rollback on error."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
