"""Deterministic readability scoring.

These functions compute a Flesch reading-ease score for a response. They are pure
(no I/O, no LLM), which makes them fast and straightforward to unit-test. The
score is a proxy for clarity: higher means easier to read. It deliberately does
not use the LLM — a cheap, transparent, reproducible number is more useful here
than a model call, and it lets the app gate obviously-unclear input before
spending tokens on it.
"""

from __future__ import annotations

import re

_VOWELS = "aeiou"
_SENTENCE_SPLIT = re.compile(r"[.?!]")


def count_syllables(word: str) -> int:
    """Estimate the syllable count of a single word with a vowel-group heuristic.

    This is the classic approximation: count vowel groups, drop a silent
    trailing 'e', and never return less than one syllable for a non-empty word.
    It is an estimate, not a dictionary lookup, which is fine for a readability
    proxy computed over many words.
    """
    word = "".join(c for c in word.lower() if c.isalpha())
    if not word:
        return 0

    count = 1 if word[0] in _VOWELS else 0
    for i in range(1, len(word)):
        if word[i] in _VOWELS and word[i - 1] not in _VOWELS:
            count += 1
    if word.endswith("e"):
        count -= 1
    return max(count, 1)


def clarity_label(score: float) -> str:
    """Bucket a reading-ease score into a human-readable clarity band."""
    if score >= 80:
        return "clear"
    if score >= 60:
        return "moderate"
    return "dense"


def clarity_score(response: str) -> tuple[float, str]:
    """Return ``(score, label)`` for a response.

    ``score`` is the Flesch reading-ease value clamped to [0, 100]; ``label`` is
    the band from :func:`clarity_label`. An empty or sentence-less response scores
    0 ("dense").
    """
    words = response.split()
    sentences = [s for s in _SENTENCE_SPLIT.split(response) if s.strip()]
    num_words, num_sentences = len(words), len(sentences)

    if num_words == 0 or num_sentences == 0:
        return 0.0, clarity_label(0.0)

    syllables = sum(count_syllables(w) for w in words)

    # Flesch reading ease: 206.835 - 1.015*(words/sentence) - 84.6*(syllables/word)
    score = 206.835 - 1.015 * (num_words / num_sentences) - 84.6 * (syllables / num_words)
    score = max(0.0, min(100.0, score))
    score = round(score, 1)
    return score, clarity_label(score)
