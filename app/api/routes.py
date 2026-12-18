"""HTTP endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app import __version__
from app.core.config import Settings, get_settings
from app.schemas import EvaluationRequest, EvaluationResponse
from app.services.evaluator import Evaluator

router = APIRouter()


def get_evaluator(request: Request) -> Evaluator:
    evaluator = getattr(request.app.state, "evaluator", None)
    if evaluator is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "GEMINI_API_KEY is not configured")
    return evaluator


@router.get("/health", tags=["system"])
def health(request: Request) -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "judge_ready": getattr(request.app.state, "evaluator", None) is not None,
    }


@router.post("/dataset/evaluate", response_model=EvaluationResponse, tags=["evaluation"])
def evaluate_dataset(
    payload: EvaluationRequest,
    evaluator: Evaluator = Depends(get_evaluator),
    settings: Settings = Depends(get_settings),
) -> EvaluationResponse:
    """Evaluate a batch of questions that share one context."""
    limit = settings.max_questions_per_request
    if len(payload.questions) > limit:
        raise HTTPException(422, f"Maximum {limit} questions per request")
    return evaluator.evaluate_batch(payload)
