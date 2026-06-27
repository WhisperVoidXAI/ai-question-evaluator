from pydantic import BaseModel
from typing import Any, Dict, List


class QuestionInput(BaseModel):
    id: str
    question: Dict[str, Any]


class EvaluationRequest(BaseModel):
    context: str
    learning_outcomes: List[Dict[str, Any]]
    questions: List[QuestionInput]


class EvaluationOutput(BaseModel):
    question_id: str
    evaluation: Dict[str, Any]


class EvaluationResponse(BaseModel):
    total: int
    results: List[EvaluationOutput]