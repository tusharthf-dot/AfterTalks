"""SQLAlchemy ORM models.

One table, ``sessions``, mirrors the shape of the JSON records the prototype
wrote to disk — same fields, same names conceptually — but as real typed
columns in Postgres instead of a flat file. ``trend`` stays a JSON column
because its shape (per-dimension deltas, some possibly null) is exactly the
kind of small, schema-flexible blob JSON columns are for for; everything else
that's queried or filtered on is a first-class column.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import JSON


class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SessionRecord(Base):
    """A single reflection session: situation, response, scores, and coaching output."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    situation: Mapped[str] = mapped_column(Text, nullable=False)
    response: Mapped[str] = mapped_column(Text, nullable=False)
    questions: Mapped[str | None] = mapped_column(Text, nullable=True)
    reflection: Mapped[str | None] = mapped_column(Text, nullable=True)
    advice: Mapped[str | None] = mapped_column(Text, nullable=True)

    clarity: Mapped[float] = mapped_column(Float, nullable=False)
    label: Mapped[str] = mapped_column(String(20), nullable=False)

    confidence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    persuasiveness: Mapped[int | None] = mapped_column(Integer, nullable=True)
    structure: Mapped[int | None] = mapped_column(Integer, nullable=True)
    empathy: Mapped[int | None] = mapped_column(Integer, nullable=True)

    trend: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
