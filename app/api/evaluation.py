from fastapi import APIRouter, HTTPException

from app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationResponse
)

from app.services.evaluator_service import (
    evaluate_question
)

router = APIRouter()


@router.post(
    "/dataset/evaluate",
    response_model=EvaluationResponse
)
def evaluate_dataset(
    payload: EvaluationRequest
):
    """
    Evaluates all questions in the dataset.
    """

    if len(payload.questions) > 50:
        raise HTTPException(
            status_code=400,
            detail="Maximum 50 questions allowed per request."
        )

    results = []

    for q in payload.questions:

        try:

            evaluation = evaluate_question(
                context=payload.context,
                learning_outcomes=payload.learning_outcomes,
                question=q.question
            )

        except Exception as e:

            evaluation = {
                "status": "error",
                "issues": [str(e)]
            }

        results.append(
            {
                "question_id": q.id,
                "evaluation": evaluation
            }
        )

    return {
        "total": len(results),
        "results": results
    }