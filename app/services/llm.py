"""LLM judge clients. Gemini is the default; any object with ``score(prompt)`` works."""

from __future__ import annotations

import logging
from typing import Protocol

from pydantic import ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.schemas import LLMScores

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """The LLM could not produce a valid evaluation."""


class LLMJudge(Protocol):
    def score(self, prompt: str) -> LLMScores: ...


class _TransientError(Exception):
    pass


class GeminiJudge:
    """Calls Gemini with a JSON schema so the response always matches :class:`LLMScores`."""

    def __init__(self, api_key: str, model: str) -> None:
        from google import genai

        self._client = genai.Client(api_key=api_key)
        self._model = model

    @retry(
        retry=retry_if_exception_type(_TransientError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, max=8),
        reraise=True,
    )
    def _generate(self, prompt: str) -> str | None:
        from google.genai import errors, types

        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    response_mime_type="application/json",
                    response_schema=LLMScores,
                ),
            )
        except errors.ServerError as exc:  # 5xx: worth retrying
            raise _TransientError(str(exc)) from exc
        except errors.ClientError as exc:
            if exc.code == 429:  # rate limited
                raise _TransientError(str(exc)) from exc
            raise LLMError(f"Gemini rejected the request ({exc.code})") from exc
        return response.text

    def score(self, prompt: str) -> LLMScores:
        try:
            raw = self._generate(prompt)
        except _TransientError as exc:
            raise LLMError("Gemini is temporarily unavailable") from exc
        if not raw:
            raise LLMError("Empty response from Gemini")
        try:
            return LLMScores.model_validate_json(raw)
        except ValidationError as exc:
            logger.warning("Invalid judge output: %s", raw)
            raise LLMError("Gemini returned an invalid evaluation") from exc
