"""Hybrid evaluation pipeline: rule checks → LLM judge → deterministic scoring."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from app.core.config import Settings
from app.schemas import (
    Evaluation,
    EvaluationRequest,
    EvaluationResponse,
    LearningOutcome,
    LLMScores,
    Question,
    QuestionResult,
    Status,
    Summary,
)
from app.services.llm import LLMError, LLMJudge
from app.services.prompt import build_prompt
from app.services.validation import validate_question

logger = logging.getLogger(__name__)

# Weights reflect what matters most for a usable exam question.
WEIGHTS: dict[str, float] = {
    "context_grounding_score": 0.20,
    "clarity_score": 0.15,
    "answer_correctness_score": 0.30,
    "explanation_correctness_score": 0.10,
    "learning_outcome_alignment_score": 0.15,
    "difficulty_score": 0.10,
}

# A question with a wrong answer is never usable, whatever its other scores.
CRITICAL_MIN_ANSWER_SCORE = 2


def overall_score(scores: LLMScores) -> float:
    total = sum(getattr(scores, name) * weight for name, weight in WEIGHTS.items())
    return round(total / sum(WEIGHTS.values()), 2)


def decide_status(scores: LLMScores, overall: float, settings: Settings) -> Status:
    if scores.answer_correctness_score <= CRITICAL_MIN_ANSWER_SCORE:
        return Status.REJECTED
    if overall >= settings.accept_threshold:
        return Status.ACCEPTED
    if overall >= settings.review_threshold:
        return Status.NEEDS_REVIEW
    return Status.REJECTED


class Evaluator:
    def __init__(self, judge: LLMJudge, settings: Settings) -> None:
        self.judge = judge
        self.settings = settings

    def evaluate_question(
        self, context: str, outcomes: list[LearningOutcome], question: Question
    ) -> Evaluation:
        report = validate_question(question)
        if not report.ok:
            return Evaluation(status=Status.REJECTED, issues=report.blocking + report.warnings)

        try:
            scores = self.judge.score(build_prompt(context, outcomes, question))
        except LLMError as exc:
            return Evaluation(status=Status.ERROR, issues=[str(exc)])

        overall = overall_score(scores)
        return Evaluation(
            status=decide_status(scores, overall, self.settings),
            overall_score=overall,
            scores=scores,
            issues=report.warnings + scores.issues,
        )

    def evaluate_batch(self, request: EvaluationRequest) -> EvaluationResponse:
        def run(item):
            return QuestionResult(
                question_id=item.id,
                evaluation=self.evaluate_question(request.context, request.learning_outcomes, item.question),
            )

        workers = max(1, min(self.settings.max_concurrency, len(request.questions)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(run, request.questions))  # map keeps input order

        return EvaluationResponse(total=len(results), summary=summarize(results), results=results)


def summarize(results: list[QuestionResult]) -> Summary:
    summary = Summary()
    scored = []
    for r in results:
        status = r.evaluation.status
        setattr(summary, status.value, getattr(summary, status.value) + 1)
        if r.evaluation.scores is not None:
            scored.append(r.evaluation.overall_score)
    summary.average_score = round(sum(scored) / len(scored), 2) if scored else 0.0
    return summary
