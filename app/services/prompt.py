"""Prompt for the LLM-as-a-judge evaluation."""

from __future__ import annotations

import json

from app.schemas import LearningOutcome, Question

RUBRIC = """\
Score every dimension from 0 (very poor) to 5 (excellent):
- context_grounding_score: the question and its answer are supported by the CONTEXT only.
- clarity_score: the wording is unambiguous and grammatically correct.
- answer_correctness_score: the provided correct answer is actually correct.
- explanation_correctness_score: the explanation is correct (give 3 if no explanation is provided).
- learning_outcome_alignment_score: the question assesses at least one learning outcome
  (give 3 if no learning outcomes are provided).
- difficulty_score: the difficulty is appropriate for the material (5 = well calibrated).
List every concrete problem in `issues` as short sentences. Use an empty list if there are none."""


def build_prompt(context: str, learning_outcomes: list[LearningOutcome], question: Question) -> str:
    outcomes = json.dumps([lo.model_dump() for lo in learning_outcomes], ensure_ascii=False, indent=2)
    q = json.dumps(question.model_dump(mode="json", exclude_none=True), ensure_ascii=False, indent=2)
    return (
        "You are an expert assessment designer reviewing an AI-generated educational question.\n\n"
        f"CONTEXT:\n<<<\n{context}\n>>>\n\n"
        f"LEARNING OUTCOMES:\n{outcomes}\n\n"
        f"QUESTION:\n{q}\n\n"
        f"{RUBRIC}\n"
    )
