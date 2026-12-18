"""FastAPI application factory."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes import router
from app.core.config import Settings, get_settings
from app.services.evaluator import Evaluator
from app.services.llm import LLMJudge

logger = logging.getLogger("app")


def create_app(settings: Settings | None = None, judge: LLMJudge | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if judge is None and settings.gemini_api_key:
        from app.services.llm import GeminiJudge

        judge = GeminiJudge(settings.gemini_api_key, settings.gemini_model)

    app = FastAPI(
        title="AI Question Evaluator",
        version=__version__,
        description="Hybrid rule-based + LLM-as-a-judge quality evaluation for educational questions.",
    )
    app.state.evaluator = Evaluator(judge, settings) if judge else None
    app.dependency_overrides[get_settings] = lambda: settings
    app.include_router(router)

    @app.middleware("http")
    async def request_log(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "%s %s -> %s (%.0f ms) id=%s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed,
            request_id,
        )
        return response

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    return app


app = create_app()
