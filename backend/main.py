import os

from dotenv import load_dotenv
from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from exceptions import AppError
from logging_config import configure_logging
from models import (
    CompetitorRequest,
    CompetitorResponse,
    CopyRequest,
    CopyResponse,
    ErrorResponse,
    HealthCheck,
    HistoryRecordResponse,
    ImageBriefRequest,
    ImageBriefResponse,
    SearchHistoryResponse,
)
from services.copy_service import generate_copy_response
from services.history_service import get_history_record, get_search_history
from services.image_brief_service import generate_image_brief_response
from services.competitor_service import get_competitors_response

load_dotenv()
logger = configure_logging()


def get_cors_origins() -> list[str]:
    raw_value = os.getenv("CORS_ALLOW_ORIGINS", "*").strip()
    if not raw_value or raw_value == "*":
        return ["*"]

    origins = []
    for origin in raw_value.split(","):
        normalized = origin.strip().rstrip("/")
        if normalized:
            origins.append(normalized)

    return origins or ["*"]


app = FastAPI(
    title="AmzFlow API",
    description="竞品驱动的亚马逊电商内容自动化工具 API",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def build_error_response(status_code: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
            }
        },
    )


@app.get("/", response_model=HealthCheck)
async def root():
    return HealthCheck()


@app.get("/health", response_model=HealthCheck)
async def health_check():
    return HealthCheck()


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError):
    logger.warning("Handled app error on %s: %s", request.url.path, exc.code)
    return build_error_response(exc.status_code, exc.code, exc.message, exc.details)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    logger.warning("Request validation failed on %s", request.url.path)
    return build_error_response(
        422,
        "VALIDATION_ERROR",
        "请求参数不合法",
        {"fields": exc.errors()},
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return build_error_response(
        500,
        "INTERNAL_ERROR",
        "服务内部错误，请稍后重试",
    )


@app.post(
    "/api/competitors",
    response_model=CompetitorResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}, 502: {"model": ErrorResponse}},
)
async def get_competitors(request: CompetitorRequest):
    return await get_competitors_response(request)


@app.post(
    "/api/copy",
    response_model=CopyResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def generate_copy(request: CopyRequest):
    return generate_copy_response(request)


@app.get(
    "/api/history",
    response_model=SearchHistoryResponse,
    responses={500: {"model": ErrorResponse}},
)
async def list_history(limit: int = Query(default=12, ge=1, le=30)):
    return get_search_history(limit=limit)


@app.get(
    "/api/history/{record_id}",
    response_model=HistoryRecordResponse,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def get_history(record_id: str):
    return get_history_record(record_id)


@app.post(
    "/api/image-brief",
    response_model=ImageBriefResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def generate_image_brief(request: ImageBriefRequest):
    return generate_image_brief_response(request)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT") or os.getenv("BACKEND_PORT", 8000)),
        reload=True,
    )
