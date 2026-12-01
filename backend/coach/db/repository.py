"""Session persistence, backed by Postgres.

This replaces the prototype's flat ``current_user.json`` file with real rows in
a ``sessions`` table. The function signatures are deliberately close to the old
``coach/storage.py`` (``load_sessions`` / ``append_session`` / ``build_session``)
so the coaching orchestration in ``app/cli.py`` and ``app/api.py`` barely
changes — only the storage backend underneath it does.
"""

from __future__ import annotations

from typing import Any

from coach.db.models import SessionRecord
from coach.db.session import session_scope


def build_session(
    *,
    situation: str,
    response: str,
    questions: str,
    reflection: str,
    clarity: float,
    label: str,
    advice: str,
    dimension_scores: dict[str, int | None],
    trend: dict[str, float | None] | None = None,
) -> dict[str, Any]:
    """Assemble a session dict with a stable schema, ready to persist."""
    return {
        "Situation": situation,
        "Response": response,
        "Questions": questions,
        "Reflection": reflection,
        "Clarity": clarity,
        "Label": label,
        "Advice": advice,
        "Confidence": dimension_scores.get("Confidence"),
        "Persuasiveness": dimension_scores.get("Persuasiveness"),
        "Structure": dimension_scores.get("Structure"),
        "Empathy": dimension_scores.get("Empathy"),
        "Trend": trend,
    }


def _to_dict(record: SessionRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "Situation": record.situation,
        "Response": record.response,
        "Questions": record.questions,
        "Reflection": record.reflection,
        "Clarity": record.clarity,
        "Label": record.label,
        "Advice": record.advice,
        "Confidence": record.confidence,
        "Persuasiveness": record.persuasiveness,
        "Structure": record.structure,
        "Empathy": record.empathy,
        "Trend": record.trend,
        "CreatedAt": record.created_at.isoformat() if record.created_at else None,
    }


def load_sessions() -> list[dict[str, Any]]:
    """Return all sessions, oldest first — the ordering trend computation relies on."""
    with session_scope() as db:
        records = db.query(SessionRecord).order_by(SessionRecord.created_at.asc(), SessionRecord.id.asc()).all()
        return [_to_dict(r) for r in records]


def append_session(session: dict[str, Any]) -> dict[str, Any]:
    """Insert a new session row and return it (including its assigned id)."""
    with session_scope() as db:
        record = SessionRecord(
            situation=session["Situation"],
            response=session["Response"],
            questions=session.get("Questions"),
            reflection=session.get("Reflection"),
            advice=session.get("Advice"),
            clarity=session["Clarity"],
            label=session["Label"],
            confidence=session.get("Confidence"),
            persuasiveness=session.get("Persuasiveness"),
            structure=session.get("Structure"),
            empathy=session.get("Empathy"),
            trend=session.get("Trend"),
        )
        db.add(record)
        db.flush()  # assigns record.id without ending the transaction
        result = _to_dict(record)
    return result


def update_trend(session_id: int, trend: dict[str, float | None]) -> None:
    """Patch the trend field on an existing session (used right after insert)."""
    with session_scope() as db:
        record = db.get(SessionRecord, session_id)
        if record is not None:
            record.trend = trend
