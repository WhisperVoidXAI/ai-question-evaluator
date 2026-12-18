"""Runtime settings read from environment variables (and an optional .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    max_questions_per_request: int = 50
    max_concurrency: int = 5
    accept_threshold: float = 4.0
    review_threshold: float = 2.5


@lru_cache
def get_settings() -> Settings:
    load_dotenv()
    defaults = Settings()
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
        gemini_model=os.getenv("GEMINI_MODEL", defaults.gemini_model),
        max_questions_per_request=int(os.getenv("MAX_QUESTIONS", defaults.max_questions_per_request)),
        max_concurrency=int(os.getenv("MAX_CONCURRENCY", defaults.max_concurrency)),
        accept_threshold=float(os.getenv("ACCEPT_THRESHOLD", defaults.accept_threshold)),
        review_threshold=float(os.getenv("REVIEW_THRESHOLD", defaults.review_threshold)),
    )
