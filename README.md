# AI Evaluation Engine

## Overview
A FastAPI-based service for evaluating AI-generated educational questions using a hybrid approach:

- **LLM-based reasoning (Gemini)**
- **Rule-based validation (pre-checks)**
- **Deterministic scoring aggregation**

The system evaluates question quality across multiple dimensions:
- Context grounding
- Answer correctness
- Question clarity
- Learning outcome alignment
- MCQ structural validity
- Difficulty estimation

---

## Core Idea

Each question is treated as an independent evaluation unit.

The system:
1. Validates structure (MCQ rules, completeness)
2. Builds an evaluation prompt
3. Sends request to Gemini
4. Parses strict JSON output
5. Applies scoring aggregation
6. Returns structured evaluation result

---

## Tech Stack

- FastAPI
- Pydantic
- Google Gemini (LLM-as-a-judge)
- Tenacity (retry handling)
- Python-dotenv

---

## Run Locally

### 1. Install dependencies
```bash
pip install -r requirements.txt
2. Start server
uvicorn app.main:app --reload
3. Open API docs
http://127.0.0.1:8000/docs
API Endpoint
POST /dataset/evaluate

Evaluates a batch of questions against a shared context.

Request Schema
{
  "context": "string",
  "learning_outcomes": [
    {
      "id": "LO_1",
      "text": "Explain evaporation"
    }
  ],
  "questions": [
    {
      "id": "Q1",
      "question": {
        "type": "MCQ",
        "question": "What happens during evaporation?",
        "choices": [
          "Option A",
          "Option B",
          "Option C",
          "Option D"
        ],
        "correct_answer": "Option A"
      }
    }
  ]
}
Response Schema

Each question returns an evaluation object:

{
  "question_id": "Q1",
  "evaluation": {
    "context_grounding_score": 0,
    "clarity_score": 0,
    "answer_correctness_score": 0,
    "explanation_correctness_score": 0,
    "learning_outcome_alignment_score": 0,
    "difficulty_score": 0,
    "overall_score": 0,
    "status": "accepted | rejected | needs_review",
    "issues": [
      "string"
    ]
  }
}
Status Definitions
Status	Meaning
accepted	Question is valid and usable
needs_review	Partially valid, requires human review
rejected	Invalid or low-quality question
Validation Rules
MCQ Requirements
Must include question, choices, and correct_answer
Choices should be meaningful and non-duplicated
Correct answer must exist in choices
Structural Rules
Questions must align with provided context
Must match at least one learning outcome
Constraints
Each request processes questions sequentially
Each question triggers one LLM call (Gemini)
Recommended max batch size: 50 questions
Large batches may increase latency
Error Handling

The system is designed to be resilient:

If a single question fails → it returns an error object for that question only
Dataset processing continues even if individual evaluations fail
Invalid Gemini responses are safely handled
Design Notes
LLM is used for reasoning, not deterministic scoring
Final score is aggregated from multiple dimensions
Prompt is strictly enforced to return JSON only
System prioritizes consistency over creativity
Example Curl
curl -X POST "http://127.0.0.1:8000/dataset/evaluate" \
-H "Content-Type: application/json" \
-d '{
  "context": "Water evaporates when heated and turns into vapor.",
  "learning_outcomes": [
    {
      "id": "LO_1",
      "text": "Explain evaporation"
    }
  ],
  "questions": [
    {
      "id": "Q1",
      "question": {
        "type": "MCQ",
        "question": "What happens during evaporation?",
        "choices": [
          "Liquid becomes vapor",
          "Vapor becomes liquid",
          "Water freezes",
          "Water condenses"
        ],
        "correct_answer": "Liquid becomes vapor"
      }
    }
  ]
}'
Limitations
Requires valid Gemini API key
Latency depends on LLM response time
Not optimized for real-time high-throughput workloads
Evaluation is probabilistic (LLM-based), not fully deterministic
Future Improvements (Optional)
Add caching layer for repeated questions
Add batch parallel processing
Add admin dashboard for evaluation analytics
Add dataset-level scoring aggregation
Add test suite (pytest)
License

Internal prototype / evaluation system (not production licensed unless specified).