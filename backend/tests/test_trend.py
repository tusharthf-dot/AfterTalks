"""Tests for cross-session trend computation."""

from coach.coaching.trend import compute_trend
from coach.config import DEFAULT_CONFIG

DIMS = DEFAULT_CONFIG.dimensions


def _session(**scores):
    base = {dim: None for dim in DIMS}
    base.update(scores)
    return base


def test_too_few_sessions_returns_empty():
    sessions = [_session(Confidence=5) for _ in range(DEFAULT_CONFIG.trend_min_sessions - 1)]
    assert compute_trend(sessions) == {}


def test_improvement_is_positive():
    # First 5 sessions score 4 on Confidence; last 5 score 8 -> +4 trend.
    early = [_session(Confidence=4) for _ in range(5)]
    late = [_session(Confidence=8) for _ in range(5)]
    trend = compute_trend(early + late)
    assert trend["Confidence"] == 4.0


def test_decline_is_negative():
    early = [_session(Persuasiveness=9) for _ in range(5)]
    late = [_session(Persuasiveness=6) for _ in range(5)]
    trend = compute_trend(early + late)
    assert trend["Persuasiveness"] == -3.0


def test_all_none_dimension_yields_none():
    sessions = [_session() for _ in range(10)]  # every dimension None
    trend = compute_trend(sessions)
    assert all(v is None for v in trend.values())


def test_partial_none_is_skipped_not_crashed():
    early = [_session(Empathy=v) for v in (5, None, 5, None, 5)]  # avg of present = 5
    late = [_session(Empathy=v) for v in (7, 7, None, 7, None)]   # avg of present = 7
    trend = compute_trend(early + late)
    assert trend["Empathy"] == 2.0
