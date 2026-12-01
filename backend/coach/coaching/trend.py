"""Progress trend across sessions.

Compares the average of the first ``trend_window`` sessions (the baseline) with
the average of the last ``trend_window`` sessions (current) for each dimension,
once there are enough sessions for the comparison to be meaningful. A positive
value means the dimension has improved. Sessions with a missing (``None``) score
for a dimension are skipped for that dimension.
"""

from __future__ import annotations

from collections.abc import Sequence

from coach.config import DEFAULT_CONFIG, CoachConfig


def compute_trend(
    sessions: Sequence[dict],
    config: CoachConfig = DEFAULT_CONFIG,
) -> dict[str, float | None]:
    """Return dimension -> (current_avg - baseline_avg), or ``{}`` if too few sessions."""
    if len(sessions) < config.trend_min_sessions:
        return {}

    window = config.trend_window
    baseline, current = sessions[:window], sessions[-window:]

    trend: dict[str, float | None] = {}
    for dim in config.dimensions:
        baseline_avg = _average(baseline, dim)
        current_avg = _average(current, dim)
        if baseline_avg is None or current_avg is None:
            trend[dim] = None
        else:
            trend[dim] = round(current_avg - baseline_avg, 2)
    return trend


def _average(sessions: Sequence[dict], dimension: str) -> float | None:
    """Mean of a dimension's non-null scores across sessions, or ``None`` if all null."""
    values = [s[dimension] for s in sessions if s.get(dimension) is not None]
    return sum(values) / len(values) if values else None
