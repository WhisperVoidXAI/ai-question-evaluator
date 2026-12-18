"""Request / response models for the evaluation API."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class QuestionType(str, Enum):
    MCQ = "MCQ"
    TRUE_FALSE = "TRUE_FALSE"
    SHORT_ANSWER = "SHORT_ANSWER"
    ESSAY = "ESSAY"


class LearningOutcome(BaseModel):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1)


class Question(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: QuestionType
    question: str
    choices: list[str] | None = None
    correct_answer: str | None = None
    explanation: str | None = None


class QuestionItem(BaseModel):
    id: str = Field(min_length=1)
    question: Question


class EvaluationRequest(BaseModel):
    context: str = Field(min_length=1, description="Source material the questions must be grounded in")
    learning_outcomes: list[LearningOutcome] = Field(default_factory=list)
    questions: list[QuestionItem] = Field(min_length=1)


class Status(str, Enum):
    ACCEPTED = "accepted"
    NEEDS_REVIEW = "needs_review"
    REJECTED = "rejected"
    ERROR = "error"


SCORE = Field(ge=0, le=5)


class LLMScores(BaseModel):
    """The exact JSON shape the LLM judge must return (scores are 0–5)."""

    context_grounding_score: int = SCORE
    clarity_score: int = SCORE
    answer_correctness_score: int = SCORE
    explanation_correctness_score: int = SCORE
    learning_outcome_alignment_score: int = SCORE
    difficulty_score: int = SCORE
    issues: list[str] = Field(default_factory=list)


class Evaluation(BaseModel):
    status: Status
    overall_score: float = 0.0
    scores: LLMScores | None = None
    issues: list[str] = Field(default_factory=list)


class QuestionResult(BaseModel):
    question_id: str
    evaluation: Evaluation


class Summary(BaseModel):
    accepted: int = 0
    needs_review: int = 0
    rejected: int = 0
    error: int = 0
    average_score: float = 0.0


class EvaluationResponse(BaseModel):
    total: int
    summary: Summary
    results: list[QuestionResult]
