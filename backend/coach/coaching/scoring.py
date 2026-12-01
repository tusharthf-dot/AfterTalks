"""Subjective dimension scoring via the LLM.

Scores a response on four dimensions (Confidence, Persuasiveness, Structure,
Empathy) against an explicit rubric. The rubric prompt is unchanged in spirit
from the prototype — it was already good — but the JSON parsing is hardened:
fenced code blocks are stripped, and any failure returns a well-formed dict of
``None`` values rather than raising, so one bad model response never crashes a
session.
"""

from __future__ import annotations

import json
import re

from coach.config import DEFAULT_CONFIG, CoachConfig
from coach.llm import LlmClient

_RUBRIC = """Role: Your task as a communication coach is to score four subjective dimensions of the input. The dimensions and their score bands are:

Confidence:
1-3: hedging/unsure words - "maybe", "I think", "I guess" and similar qualifiers that soften the statement.
4-7: a mix of unsure and direct language.
8-10: direct, assertive, no hedging.

Persuasiveness:
1-3: no reason given, just stating demands or opinions.
4-7: a reason is present but weak or not clearly relevant.
8-10: a relevant, strong reason is present.

Structure:
1-3: rambling, nothing connects, no clear order.
4-7: mostly connected but jumps to unrelated points sometimes.
8-10: consecutive sentences connect; only jumps between related points.

Empathy:
1-3: only about the speaker's own view/judgment, no acknowledgment of the other person.
4-7: some attempt to acknowledge or account for the other person's interest.
8-10: explicitly considers or names the other person's perspective or feelings.

Special instructions:
1. For Persuasiveness, judge whether the reason is actually relevant and strong for this specific situation.
2. For Empathy, judge whether the response acknowledges what the other person would have felt or experienced.
3. Avoid any explanation, opinion, or prose.

Input:
Situation: {situation}
Response: {response}

Output ONLY a JSON object with exactly these four keys (Confidence, Persuasiveness, Structure, Empathy), integer values 1-10, and nothing else — no markdown fences, no explanation."""

_EMPTY_SCORES = {dim: None for dim in DEFAULT_CONFIG.dimensions}


def score_dimensions(
    situation: str,
    response: str,
    llm: LlmClient,
    config: CoachConfig = DEFAULT_CONFIG,
) -> dict[str, int | None]:
    """Return a dict of dimension -> integer score (or ``None`` on parse failure)."""
    prompt = _RUBRIC.format(situation=situation, response=response)
    raw = llm.chat(prompt, temperature=config.llm.scoring_temperature)
    parsed = _parse_scores(raw, config.dimensions)
    return parsed


def _parse_scores(raw: str, dimensions: tuple[str, ...]) -> dict[str, int | None]:
    """Parse the model's JSON, tolerating code fences and extra surrounding text."""
    text = raw.strip()
    # Strip ```json ... ``` fences if the model added them despite instructions.
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    # Grab the first {...} block if the model wrapped it in prose.
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        text = match.group(0)

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return dict(_EMPTY_SCORES)

    return {dim: _coerce_int(data.get(dim)) for dim in dimensions}


def _coerce_int(value: object) -> int | None:
    try:
        return int(value)  # handles ints and numeric strings
    except (TypeError, ValueError):
        return None
