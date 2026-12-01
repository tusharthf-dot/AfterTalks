"""Tests for dimension-score parsing.

Uses a fake LLM client so no network call happens: we control exactly what the
"model" returns and assert the parser handles clean JSON, fenced JSON, JSON
wrapped in prose, and malformed output (which must degrade to all-None, never
raise).
"""

from coach.coaching.scoring import score_dimensions
from coach.config import DEFAULT_CONFIG

DIMS = DEFAULT_CONFIG.dimensions


class FakeLlm:
    """Returns a canned string from .chat(), ignoring the prompt."""

    def __init__(self, reply: str):
        self._reply = reply

    def chat(self, prompt: str, temperature=None) -> str:  # noqa: D401
        return self._reply


def test_parses_clean_json():
    reply = '{"Confidence": 8, "Persuasiveness": 5, "Structure": 7, "Empathy": 3}'
    scores = score_dimensions("s", "r", FakeLlm(reply))
    assert scores == {"Confidence": 8, "Persuasiveness": 5, "Structure": 7, "Empathy": 3}


def test_parses_fenced_json():
    reply = '```json\n{"Confidence": 6, "Persuasiveness": 6, "Structure": 6, "Empathy": 6}\n```'
    scores = score_dimensions("s", "r", FakeLlm(reply))
    assert all(scores[d] == 6 for d in DIMS)


def test_parses_json_wrapped_in_prose():
    reply = 'Here are the scores: {"Confidence": 2, "Persuasiveness": 3, "Structure": 4, "Empathy": 5} done.'
    scores = score_dimensions("s", "r", FakeLlm(reply))
    assert scores["Empathy"] == 5


def test_malformed_output_degrades_to_none():
    scores = score_dimensions("s", "r", FakeLlm("sorry, I can't do that"))
    assert scores == {d: None for d in DIMS}


def test_numeric_strings_are_coerced():
    reply = '{"Confidence": "9", "Persuasiveness": "1", "Structure": "5", "Empathy": "5"}'
    scores = score_dimensions("s", "r", FakeLlm(reply))
    assert scores["Confidence"] == 9 and isinstance(scores["Confidence"], int)
