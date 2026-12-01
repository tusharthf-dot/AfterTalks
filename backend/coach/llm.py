"""Thin wrapper around the Groq chat-completions API.

Isolating the LLM call behind one small class means the coaching functions depend
on an interface (``chat``) rather than the Groq SDK directly. That keeps the API
key handling in one place, makes the temperature/model policy explicit, and lets
tests inject a fake client instead of hitting the network.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

from coach.config import DEFAULT_CONFIG, LlmConfig


class LlmClient:
    """Wraps a Groq client. The underlying SDK client is created lazily."""

    def __init__(self, config: LlmConfig = DEFAULT_CONFIG.llm) -> None:
        self._config = config
        self._client = None

    def _get_client(self):
        if self._client is None:
            load_dotenv()
            api_key = os.getenv(self._config.api_key_env)
            if not api_key:
                raise RuntimeError(
                    f"Missing API key: set {self._config.api_key_env} in your environment "
                    "or .env file."
                )
            from groq import Groq

            self._client = Groq(api_key=api_key)
        return self._client

    def chat(self, prompt: str, temperature: float | None = None) -> str:
        """Send a single-user-message prompt and return the assistant text."""
        client = self._get_client()
        result = client.chat.completions.create(
            model=self._config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self._config.generation_temperature if temperature is None else temperature,
        )
        return result.choices[0].message.content
