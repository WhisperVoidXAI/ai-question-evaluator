from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse

from app.api.evaluation import (
    router as evaluation_router
)

app = FastAPI(
    title="AI Evaluation Engine",
    version="0.1.0"
)

app.include_router(
    evaluation_router
)


@app.get("/health")
def health():
    return {
        "status": "ok"
    }


@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception
):
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": str(exc)
        }
    )