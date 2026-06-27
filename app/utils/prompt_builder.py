import json
from typing import Any, Dict, List


def build_evaluation_prompt(
    context: str,
    learning_outcomes: List[Dict[str, Any]],
    question: Dict[str, Any]
) -> str:
    """
    Builds a structured evaluation prompt for Gemini.
    """

    learning_outcomes_json = json.dumps(
        learning_outcomes,
        ensure_ascii=False,
        indent=2
    )

    question_json = json.dumps(
        question,
        ensure_ascii=False,
        indent=2
    )

    return f"""
You are an expert educational evaluator.

Evaluate the educational question below.

CONTEXT:
{context}

LEARNING OUTCOMES:
{learning_outcomes_json}

QUESTION:
{question_json}

Return ONLY valid JSON.

Required JSON format:

{{
  "context_grounding_score": 0,
  "clarity_score": 0,
  "answer_correctness_score": 0,
  "explanation_correctness_score": 0,
  "learning_outcome_alignment_score": 0,
  "difficulty_score": 0,
  "issues": []
}}

Evaluation Rules:

- Check if the question is grounded in the context.
- Check question clarity.
- Check answer correctness.
- Check explanation correctness.
- Check learning outcome alignment.
- Check difficulty appropriateness.
- Verify question type validity.
- For MCQ questions verify choices are meaningful.
- For MCQ questions verify choices are not duplicated.
- Report all problems inside issues list.
- Return JSON only.
- No markdown.
- No explanations outside JSON.
"""