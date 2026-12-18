"""Deterministic structural checks run before the LLM is called.

Blocking problems (e.g. the correct answer is not among the choices) reject the question
immediately, which saves an API call and makes the result fully reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas import Question, QuestionType

TRUE_FALSE_VALUES = {"true", "false", "صح", "خطأ", "صحيح"}


@dataclass
class ValidationReport:
    blocking: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.blocking


def _norm(value: str) -> str:
    return " ".join(value.split()).casefold()


def validate_question(q: Question) -> ValidationReport:
    report = ValidationReport()

    if not q.question.strip():
        report.blocking.append("Question text is empty.")

    if q.type is QuestionType.MCQ:
        choices = [c for c in (q.choices or []) if c and c.strip()]
        if len(choices) < 2:
            report.blocking.append("MCQ must have at least two non-empty choices.")
        normalized = [_norm(c) for c in choices]
        if len(set(normalized)) != len(normalized):
            report.blocking.append("MCQ choices contain duplicates.")
        if not q.correct_answer or not q.correct_answer.strip():
            report.blocking.append("MCQ is missing correct_answer.")
        elif _norm(q.correct_answer) not in normalized:
            report.blocking.append("correct_answer is not one of the choices.")
        if len(choices) == 2:
            report.warnings.append("MCQ has only two choices; consider at least four.")

    elif q.type is QuestionType.TRUE_FALSE:
        if not q.correct_answer or _norm(q.correct_answer) not in TRUE_FALSE_VALUES:
            report.blocking.append("TRUE_FALSE correct_answer must be true or false.")

    elif q.type is QuestionType.SHORT_ANSWER and not (q.correct_answer or "").strip():
        report.blocking.append("SHORT_ANSWER is missing correct_answer.")

    if q.type is not QuestionType.MCQ and q.choices:
        report.warnings.append(f"{q.type.value} question should not include choices.")

    return report
