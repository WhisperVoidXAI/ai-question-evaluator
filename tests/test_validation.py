import pytest

from app.schemas import Question
from app.services.validation import validate_question


def q(**kw):
    return Question(**{"type": "MCQ", "question": "Q?", **kw})


def test_valid_mcq():
    assert validate_question(q(choices=["a", "b", "c", "d"], correct_answer="A ")).ok


@pytest.mark.parametrize(
    "kw",
    [
        {"choices": ["a"], "correct_answer": "a"},
        {"choices": ["a", "A", "b"], "correct_answer": "a"},
        {"choices": ["a", "b"], "correct_answer": "c"},
        {"choices": ["a", "b"]},
        {"question": "  ", "choices": ["a", "b"], "correct_answer": "a"},
    ],
)
def test_invalid_mcq(kw):
    assert not validate_question(q(**kw)).ok


def test_true_false():
    assert validate_question(Question(type="TRUE_FALSE", question="x", correct_answer="True")).ok
    assert not validate_question(Question(type="TRUE_FALSE", question="x", correct_answer="maybe")).ok


def test_short_answer_requires_answer():
    assert not validate_question(Question(type="SHORT_ANSWER", question="x")).ok


def test_two_choice_mcq_warns():
    report = validate_question(q(choices=["a", "b"], correct_answer="a"))
    assert report.ok and report.warnings
