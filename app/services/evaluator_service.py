from typing import Any, Dict, List
import json

from app.services.gemini_client import call_gemini
from app.utils.prompt_builder import build_evaluation_prompt


def compute_overall(scores: Dict[str, Any]) -> float:
    """
    Computes overall evaluation score.
    """

    score_fields = [
        "context_grounding_score",
        "clarity_score",
        "answer_correctness_score",
        "explanation_correctness_score",
        "learning_outcome_alignment_score",
        "difficulty_score"
    ]

    values = []

    for field in score_fields:
        value = scores.get(field)

        if isinstance(value, (int, float)):
            values.append(float(value))

    if not values:
        return 0.0

    return round(sum(values) / len(values), 2)


def decide_status(overall_score: float) -> str:
    """
    Determines final evaluation status.
    """

    if overall_score >= 4:
        return "accepted"

    if overall_score >= 2.5:
        return "needs_review"

    return "rejected"


def safe_json_parse(text: str) -> Dict[str, Any]:
    """
    Parses Gemini JSON safely.
    """

    text = text.strip()

    if text.startswith("```json"):
        text = text.replace("```json", "")
        text = text.replace("```", "")

    return json.loads(text)


def evaluate_question(
    context: str,
    learning_outcomes: List[Dict[str, Any]],
    question: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Evaluates a single question.
    """

    prompt = build_evaluation_prompt(
        context=context,
        learning_outcomes=learning_outcomes,
        question=question
    )

    raw_response = call_gemini(prompt)

    result = safe_json_parse(raw_response)

    overall = compute_overall(result)

    result["overall_score"] = overall
    result["status"] = decide_status(overall)

    return result