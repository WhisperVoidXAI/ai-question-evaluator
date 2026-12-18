<div align="center">

# 🎓 AI Question Evaluator

**Hybrid rule-based + LLM-as-a-judge quality control for AI-generated educational questions.**

[![CI](https://github.com/WhisperVoidXAI/ai-question-evaluator/actions/workflows/ci.yml/badge.svg)](https://github.com/WhisperVoidXAI/ai-question-evaluator/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

---

## Why

LLMs can generate thousands of exam questions in minutes — but many of them have an answer that is
not among the choices, duplicated options, facts that are not in the source material, or wording that
misses the learning outcome. Reviewing them by hand does not scale.

This service scores every question on six dimensions and returns a clear decision:
**`accepted`**, **`needs_review`** or **`rejected`**.

## How it works

```
             ┌─────────────────────┐   blocking issue   ┌──────────────┐
question ──► │ 1. Rule-based checks │ ─────────────────► │   rejected   │  (no API call)
             └─────────┬───────────┘                    └──────────────┘
                       │ ok
             ┌─────────▼───────────┐
             │ 2. Gemini judge      │  JSON schema output, retries on 429/5xx
             └─────────┬───────────┘
                       │ 6 scores (0–5) + issues
             ┌─────────▼───────────┐
             │ 3. Weighted scoring  │  deterministic thresholds + critical rule
             └─────────┬───────────┘
                       ▼
          accepted / needs_review / rejected
```

1. **Rule-based pre-checks** (deterministic, free): empty question, fewer than two MCQ choices,
   duplicated choices (case/whitespace-insensitive), correct answer missing or not among the choices,
   invalid TRUE/FALSE answers, missing short answers.
2. **LLM judge**: Gemini scores each dimension with a strict rubric. Output is forced into a JSON
   schema and validated with Pydantic — no regex parsing of free text.
3. **Deterministic aggregation**: a weighted average decides the status. A question whose answer is
   wrong (`answer_correctness_score ≤ 2`) is **always rejected**, whatever its other scores.

| Dimension | Weight |
|---|---|
| Answer correctness | 30% |
| Context grounding | 20% |
| Clarity | 15% |
| Learning-outcome alignment | 15% |
| Explanation correctness | 10% |
| Difficulty calibration | 10% |

Questions in a batch are evaluated **in parallel** (configurable), results keep the input order, and a
failure on one question never fails the whole batch.

## Quick start

```bash
git clone https://github.com/WhisperVoidXAI/ai-question-evaluator.git
cd ai-question-evaluator
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # add your GEMINI_API_KEY
uvicorn app.main:app --reload
```

Interactive docs: <http://127.0.0.1:8000/docs>

```bash
curl -X POST http://127.0.0.1:8000/dataset/evaluate \
     -H "Content-Type: application/json" \
     -d @examples/request.json
```

### Docker

```bash
docker build -t question-evaluator .
docker run -p 8000:8000 --env-file .env question-evaluator
```

## API

### `POST /dataset/evaluate`

Request — see [`examples/request.json`](examples/request.json):

| Field | Type | Notes |
|---|---|---|
| `context` | string | Source material the questions must be grounded in |
| `learning_outcomes` | `[{id, text}]` | Optional |
| `questions` | `[{id, question}]` | 1 – `MAX_QUESTIONS` items |
| `question.type` | `MCQ` · `TRUE_FALSE` · `SHORT_ANSWER` · `ESSAY` | |
| `question.choices` / `correct_answer` / `explanation` | | Extra fields are allowed |

Response:

```json
{
  "total": 2,
  "summary": { "accepted": 1, "needs_review": 0, "rejected": 1, "error": 0, "average_score": 4.8 },
  "results": [
    {
      "question_id": "Q1",
      "evaluation": {
        "status": "accepted",
        "overall_score": 4.8,
        "scores": {
          "context_grounding_score": 5, "clarity_score": 5, "answer_correctness_score": 5,
          "explanation_correctness_score": 4, "learning_outcome_alignment_score": 5,
          "difficulty_score": 4, "issues": []
        },
        "issues": []
      }
    },
    {
      "question_id": "Q2",
      "evaluation": {
        "status": "rejected", "overall_score": 0.0, "scores": null,
        "issues": ["MCQ choices contain duplicates.", "correct_answer is not one of the choices."]
      }
    }
  ]
}
```

| Status | Meaning |
|---|---|
| `accepted` | Ready to use |
| `needs_review` | Usable after a human check |
| `rejected` | Structural problem, wrong answer, or low score |
| `error` | The LLM failed for this question only — safe to retry |

### `GET /health`

Returns `status`, `version` and whether the judge is configured.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | — | Required for evaluation (`/health` works without it) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Judge model |
| `MAX_QUESTIONS` | `50` | Max questions per request |
| `MAX_CONCURRENCY` | `5` | Parallel LLM calls per request |
| `ACCEPT_THRESHOLD` | `4.0` | Minimum score for `accepted` |
| `REVIEW_THRESHOLD` | `2.5` | Minimum score for `needs_review` |

## Project structure

```
app/
├── main.py             # app factory, request-ID + timing middleware, error handler
├── schemas.py          # Pydantic request/response models
├── core/config.py      # settings from environment
├── api/routes.py       # /health, /dataset/evaluate
└── services/
    ├── validation.py   # deterministic structural checks
    ├── prompt.py       # rubric prompt
    ├── llm.py          # Gemini judge (JSON schema, retries)
    └── evaluator.py    # pipeline, weighted scoring, parallel batches
tests/                  # pytest suite (fake judge, no network)
examples/request.json
```

## Development

```bash
pip install -r requirements-dev.txt
ruff check .
pytest
```

## License

[MIT](LICENSE)

---

<div dir="rtl">

### نبذة بالعربية

خدمة API تقيّم جودة الأسئلة التعليمية المولّدة بالذكاء الاصطناعي. تبدأ بفحوصات هيكلية ثابتة (مثل تكرار
الخيارات أو أن الإجابة الصحيحة ليست ضمن الخيارات)، ثم يقيّم Gemini السؤال على ستة أبعاد، ثم يُحسب
قرار نهائي (مقبول / يحتاج مراجعة / مرفوض) بأوزان ثابتة. تتم معالجة الأسئلة بالتوازي مع اختبارات آلية كاملة.

</div>
