import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.schemas import LLMScores
from app.services.llm import LLMError

EXAMPLE = json.loads((Path(__file__).parents[1] / "examples" / "request.json").read_text(encoding="utf-8"))


class FakeJudge:
    def __init__(self, scores=None, error=None):
        self.scores = scores or LLMScores(
            context_grounding_score=5,
            clarity_score=5,
            answer_correctness_score=5,
            explanation_correctness_score=4,
            learning_outcome_alignment_score=5,
            difficulty_score=4,
        )
        self.error = error
        self.prompts = []

    def score(self, prompt):
        self.prompts.append(prompt)
        if self.error:
            raise self.error
        return self.scores


def make_client(judge=None, **settings):
    return TestClient(create_app(Settings(**settings), judge=judge))


def test_health():
    assert make_client(FakeJudge()).get("/health").json()["judge_ready"] is True
    assert make_client(None).get("/health").json()["judge_ready"] is False


def test_example_request_end_to_end():
    judge = FakeJudge()
    body = make_client(judge).post("/dataset/evaluate", json=EXAMPLE).json()
    assert body["total"] == 2
    q1, q2 = body["results"]
    assert q1["question_id"] == "Q1" and q1["evaluation"]["status"] == "accepted"
    assert q1["evaluation"]["overall_score"] == pytest.approx(4.8)
    # Q2 has duplicate choices and an answer outside the choices -> rejected without calling the LLM
    assert q2["evaluation"]["status"] == "rejected"
    assert len(q2["evaluation"]["issues"]) >= 2
    assert len(judge.prompts) == 1
    assert body["summary"] == {
        "accepted": 1,
        "needs_review": 0,
        "rejected": 1,
        "error": 0,
        "average_score": 4.8,
    }


def test_wrong_answer_is_always_rejected():
    scores = LLMScores(
        context_grounding_score=5,
        clarity_score=5,
        answer_correctness_score=1,
        explanation_correctness_score=5,
        learning_outcome_alignment_score=5,
        difficulty_score=5,
    )
    body = make_client(FakeJudge(scores)).post("/dataset/evaluate", json=EXAMPLE).json()
    assert body["results"][0]["evaluation"]["status"] == "rejected"


def test_llm_failure_only_affects_that_question():
    body = make_client(FakeJudge(error=LLMError("boom"))).post("/dataset/evaluate", json=EXAMPLE).json()
    assert body["results"][0]["evaluation"] == {
        "status": "error",
        "overall_score": 0.0,
        "scores": None,
        "issues": ["boom"],
    }
    assert body["summary"]["error"] == 1


def test_question_limit():
    res = make_client(FakeJudge(), max_questions_per_request=1).post("/dataset/evaluate", json=EXAMPLE)
    assert res.status_code == 422


def test_missing_api_key_returns_503():
    assert make_client(None).post("/dataset/evaluate", json=EXAMPLE).status_code == 503


@pytest.mark.parametrize("patch", [{"context": ""}, {"questions": []}])
def test_invalid_payload(patch):
    assert make_client(FakeJudge()).post("/dataset/evaluate", json={**EXAMPLE, **patch}).status_code == 422


def test_prompt_contains_context_and_question():
    judge = FakeJudge()
    make_client(judge).post("/dataset/evaluate", json=EXAMPLE)
    assert "Water evaporates" in judge.prompts[0]
    assert "Liquid becomes vapor" in judge.prompts[0]
