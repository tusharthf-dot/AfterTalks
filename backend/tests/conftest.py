"""Shared pytest fixtures.

Two kinds of test infrastructure live here:

- ``sqlite_db``: repository tests run against an isolated in-memory SQLite
  database rather than the real Postgres instance, by monkeypatching the
  engine/session-factory that ``coach.db.session`` exposes. This keeps the unit
  test suite fast and dependency-free while still exercising real SQLAlchemy
  ORM behaviour (inserts, ordering, JSON columns) rather than mocks.
- ``chroma_available``: the Chroma-backed store tests are integration tests —
  they need a real Chroma server reachable at the configured host/port. If one
  isn't running, those tests are skipped with a clear reason rather than
  failing, since "no Chroma running" is an environment fact, not a code bug.
"""

from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def sqlite_db(monkeypatch):
    """Point coach.db.session at a fresh in-memory SQLite database for one test."""
    from coach.db import session as db_session
    from coach.db.models import Base

    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    test_session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    monkeypatch.setattr(db_session, "engine", engine)
    monkeypatch.setattr(db_session, "SessionLocal", test_session_local)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def chroma_available():
    """Skip Chroma-dependent tests if no server is reachable at the configured host/port."""
    import httpx

    host = os.getenv("CHROMA_TEST_HOST", "localhost")
    port = int(os.getenv("CHROMA_TEST_PORT", "8100"))
    try:
        resp = httpx.get(f"http://{host}:{port}/api/v2/heartbeat", timeout=2.0)
        if resp.status_code != 200:
            pytest.skip(f"Chroma at {host}:{port} did not respond to heartbeat")
    except httpx.HTTPError:
        pytest.skip(f"No Chroma server reachable at {host}:{port} — start one to run this test")
    return {"host": host, "port": port}
