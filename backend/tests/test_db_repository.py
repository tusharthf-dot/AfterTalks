"""Tests for coach.db.repository, run against an isolated in-memory SQLite DB.

SQLite stands in for Postgres here: SQLAlchemy's Core/ORM layer is what this
code exercises, and both backends go through the same code path, so this
validates the repository logic (ordering, JSON round-tripping, trend patching)
without needing a live Postgres instance for the unit test suite. The
docker-compose stack still runs the real thing.
"""

from coach.db.repository import append_session, build_session, load_sessions, update_trend


def _sample_session(situation="s", response="r", **overrides):
    base = build_session(
        situation=situation,
        response=response,
        questions="q1?\nq2?",
        reflection="my reflection",
        clarity=82.5,
        label="clear",
        advice="Diagnosis: ...\nBetter Response: ...\nApplicable Principle: ...",
        dimension_scores={"Confidence": 7, "Persuasiveness": 6, "Structure": 8, "Empathy": 5},
    )
    base.update(overrides)
    return base


def test_append_and_load_round_trip(sqlite_db):
    saved = append_session(_sample_session())
    assert saved["id"] is not None
    assert saved["Situation"] == "s"
    assert saved["Confidence"] == 7

    loaded = load_sessions()
    assert len(loaded) == 1
    assert loaded[0]["Situation"] == "s"
    assert loaded[0]["Empathy"] == 5


def test_sessions_load_oldest_first(sqlite_db):
    append_session(_sample_session(situation="first"))
    append_session(_sample_session(situation="second"))
    append_session(_sample_session(situation="third"))

    loaded = load_sessions()
    assert [s["Situation"] for s in loaded] == ["first", "second", "third"]


def test_update_trend_patches_existing_row(sqlite_db):
    saved = append_session(_sample_session())
    assert saved["Trend"] is None

    update_trend(saved["id"], {"Confidence": 1.5, "Empathy": None})

    loaded = load_sessions()
    assert loaded[0]["Trend"] == {"Confidence": 1.5, "Empathy": None}


def test_update_trend_on_missing_id_does_not_raise(sqlite_db):
    update_trend(999999, {"Confidence": 1.0})  # no such row — should be a silent no-op


def test_null_dimension_scores_round_trip(sqlite_db):
    session = _sample_session()
    session["Confidence"] = None
    saved = append_session(session)
    loaded = load_sessions()
    assert loaded[0]["Confidence"] is None
    assert loaded[0]["Structure"] == 8  # untouched fields still round-trip correctly
